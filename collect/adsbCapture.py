# copyright (c) Mark McIntyre, 2026

import os
import sys
import datetime
import configparser
import logging
import argparse
import time

from sbs import sbs1_parsing as sbs


adsblog = logging.getLogger("adsblogger")
adsblog.setLevel(logging.INFO)


if __name__ == '__main__':
    arg_parser = argparse.ArgumentParser(description="Capture data from adsbhub.")

    arg_parser.add_argument( '-c', '--config', metavar='CONFIG_PATH', type=str,
        help="Path to the config file. Defaults to the same location as this script")

    cml_args = arg_parser.parse_args()

    cfg = configparser.ConfigParser()
    cfgfile = None
    if not cml_args.config or not os.path.isfile(cml_args.config):
        here = os.path.split(__file__)[0]
        cfgfile = os.path.join(here, 'adsbcapture.ini')
    else:
        cfgfile = cml_args.config
    if not os.path.isfile(cfgfile):
        print('unable to find config file', cfgfile)
        exit(1)

    cfg.read(cfgfile)

    datadir = os.path.expanduser(cfg['datastore']['data'])
    logdir = os.path.expanduser(cfg['datastore']['logs'])
    os.makedirs(datadir, exist_ok=True)    
    os.makedirs(logdir, exist_ok=True)    

    dtstr = datetime.datetime.now(tz=datetime.timezone.utc).strftime('%Y%m%d')
    datafile = os.path.join(datadir, f'adsbhub-{dtstr}.h5')
    db_name = os.path.join(datadir, 'sbsmessages.db')

    hostname = cfg['datasource']['hostname']
    port = int(cfg['datasource']['port'])

    nowstr = datetime.datetime.now(tz=datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
    logfilename = os.path.join(logdir, f'adsb_capture_{nowstr}.log')
    handler = logging.handlers.TimedRotatingFileHandler(logfilename, when='D', interval=1) 
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter(fmt='%(asctime)s-%(levelname)s-%(module)s-line:%(lineno)d - %(message)s', 
        datefmt='%Y/%m/%d %H:%M:%S')
    handler.setFormatter(formatter)
    adsblog.addHandler(handler)

    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.WARNING)
    formatter = logging.Formatter(fmt='%(asctime)s-%(levelname)s-%(module)s-line:%(lineno)d - %(message)s', 
        datefmt='%Y/%m/%d %H:%M:%S')
    ch.setFormatter(formatter)
    adsblog.addHandler(ch)

    adsblog.info('starting...')
    adsblog.info(f'connecting to {hostname} on {port}')
    adsblog.info(f'saving data to {datadir}')

    sbs.start(datafile, datadir, hostname, port)
    adsblog.info('....done')
