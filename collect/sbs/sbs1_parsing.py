# -*- coding: utf-8 -*-
"""
Connects to a socket serving ADS-B data in CSV format and continuously parses its output to a pandas DataFrame

Note: original code from https://github.com/aagnone3/adsb-parsing.git, then modified to operate with the current
adsbhub.org data feed and with Python 3.14 / Pandas 2.x

"""
import os
import threading
import pandas as pd
import logging
import logging.handlers
from time import sleep
import datetime
import socket
from threading import Timer

from sbs.sbs1_protocol import SBS1Entry, TransmissionMsgEntry
from adsbDatabases import SBSMessageDB

adsblog = logging.getLogger("adsblogger")


class RepeatedTimer(Timer):
    """
    See: https://hg.python.org/cpython/file/2.7/Lib/threading.py#l1079
    """
    def run(self):
        while not self.finished.is_set():
            self.finished.wait(self.interval)
            self.function(*self.args, **self.kwargs)
        self.finished.set()


class SBS1Parser(object):
    DATA_SPECS = pd.DataFrame([["message_type", str],
                               ["transmission_type", str],
                               ["session_id", float],
                               ["aircraft_id", float],
                               ["hex_ident", str],
                               ["flight_id", float],
                               ["date_message_generated", str],
                               ["time_message_generated", str],
                               ["date_message_logged", str],
                               ["time_message_logged", str],
                               ["call_sign", str],
                               ["altitude", float],
                               ["ground_speed", float],
                               ["track", float],
                               ["latitude", float],
                               ["longitude", float],
                               ["vertical_rate", float],
                               ["squawk", float],
                               ["alert_squawk_change", float],
                               ["emergency", float],
                               ["spi_ident", float],
                               ["ss_on_ground", float],
                               ], columns=["name", "dtype"])
    FIELDS = DATA_SPECS['name'].tolist()
    DTYPES = DATA_SPECS['dtype'].tolist()
    NUM_FIELDS = len(FIELDS)

    """
    Handles the formatting and DataFrame appending for the SBS-1 data
    """
    def __init__(self, file_name, dbdir):
        self.lock = threading.Lock()
        self.file_name = file_name
        self.last_seen_icao = None
        self.current_entry = None
        self.file_append_process = None
        self.dbdir = dbdir
        self.db = SBSMessageDB(self.dbdir)

    def process(self, entry):
        msg_type = entry[0]
        if msg_type == "MSG":
            # Add the completed entry to the DataFrame when we see a new ICAO
            # Otherwise, keep merging in new messages for the current ICAO
            if entry[4] != self.last_seen_icao:
                # Append the completed entry to the DataFrame in a subprocess
                if self.current_entry is not None and\
                                sorted(self.current_entry.seen_message_types) in SBS1Entry.VALID_MESSAGE_SETS:
                    with self.lock:
                        current_df = pd.Series(data=self.current_entry.data, index=SBS1Parser.FIELDS)
                        msg_df = current_df.to_frame().T
                        if len(msg_df) > 0:
                            msg_df.to_sql('sbsmessages', self.db.dbhandle, if_exists='append', index=False)
                # Regardless, create a new entry for the new ICAO
                self.current_entry = TransmissionMsgEntry(entry)
            else:
                # Merge in new data for the current ICAO
                self.current_entry.more_data(entry)
        # Update the last seen ICAO
        self.last_seen_icao = entry[4]

    def print_memory_usage(self):
        db = SBSMessageDB(self.dbdir)
        rows = db.dbhandle.execute('select count(hex_ident) from sbsmessages').fetchone()
        db.closeDatabase()
        dbsize = os.path.getsize(os.path.join(self.dbdir, 'sbsmessages.db'))/1024/1024
        adsblog.info(f"Processed {rows} rows, ~{dbsize:.2f} MB on disk")

##################################################################
def start(dump_path, dbdir, hostname, port):
    # some initial settings
    server_ip = hostname
    server_port = port
    buffer_size = 8192
    current_mb_amount = 0.0
    status_interval_s = 15
    froze_check_interval = 60 # seconds between checks to see if the feed stopped
    row_count = 0

    parser = SBS1Parser(dump_path, dbdir=dbdir)
    leftover = []

    # Set up timer interrupts for status announcing 
    status_timer = RepeatedTimer(status_interval_s, parser.print_memory_usage)
    status_timer.start()

    # initialise the row count
    db = SBSMessageDB(dbdir)
    row_count = db.dbhandle.execute('select count(hex_ident) from sbsmessages').fetchone()
    db.closeDatabase()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        start_time = datetime.datetime.now(datetime.timezone.utc).timestamp()
        s.connect((server_ip, server_port))
        while True:
            # Decode new UTF-8 data
            data = s.recv(buffer_size).decode()
            # Keep track of total data processed
            current_mb_amount += len(data) / 1024/1024
            # Split the new data into a 2-D array
            data = [d.split(',') for d in data.split('\n')]
            # Join the previous leftover data with the (incomplete) first entry
            data[0] = leftover + data[0]
            for d in data:
                if len(d) == SBS1Parser.NUM_FIELDS:
                    parser.process(d)
                else:
                    leftover = d
            curr_time = datetime.datetime.now(datetime.timezone.utc).timestamp()

            # check if the feed blocked, and if so, close and reopen the socket
            if curr_time - start_time > froze_check_interval:
                db = SBSMessageDB(dbdir)
                rows = db.dbhandle.execute('select count(hex_ident) from sbsmessages').fetchone()
                db.closeDatabase()
                if rows <= row_count:
                    adsblog.warning('feed froze, reconnecting socket')
                    s.close()
                    sleep(10)
                    s.connect((server_ip, server_port))
                row_count = rows

    status_timer.cancel()
    parser.db.closeDatabase()