# copyright Mark McIntyre, 2026

# a database class for my aircraft information

import sqlite3
import os
from time import sleep
import datetime
import requests
from bs4 import BeautifulSoup
from pyflightdata import FlightData
import pandas as pd
import argparse

from utils import getConfig


def getDetsFromAirFramesOrg(reg_id):
    """ this doesnt work - the get() returns '   \n' instead of data """
    """ probably need to spoof the browser """
    type_desc = None
    remoteurl = f'https://www.airframes.org/reg/{reg_id}'
    res = requests.get(remoteurl)
    if res.status_code == 200:
        soup = BeautifulSoup(res.text, 'html.parser')
        type_desc = soup.find('td', class_='mainname')
        type_desc = type_desc.text.strip() if hasattr(type_desc, 'text') else None
    return type_desc


def getDescFromAviationFanatic(type_code):
    type_desc = None
    remoteurl = f'https://www.aviationfanatic.com/ent_show.php?ent=4&AT_ID={type_code}'
    res = requests.get(remoteurl)
    if res.status_code == 200:
        soup = BeautifulSoup(res.text, 'html.parser')
        type_desc = soup.find('td', class_='mainname')
        type_desc = type_desc.text.strip() if hasattr(type_desc, 'text') else None
    return type_desc


def getAircraftDetailsFromBlackswan(hex_ident):
    """
    A function to collect data on an individual aircraft from the blackswan.ch website
    given its ICAO code (hex_ident)
    """

    remoteurl = f'https://blackswan.ch/?q={hex_ident:>06s}'

    res = requests.get(remoteurl)
    if res.status_code == 200:
        soup = BeautifulSoup(res.text, 'html.parser')
        hexid = soup.find('span', class_='aircraft-hex mono')
        reg_id = soup.find('span', class_='aircraft-reg-cell')
        call = soup.find('span', class_='aircraft-callsign mono')
        type_id = soup.find('span', class_='aircraft-type mono')
        type_desc = soup.find('span', class_='aircraft-model-main')

        ret_hexid = hexid.text.strip() if hasattr(hexid, 'text') else hex_ident
        reg_id = reg_id.text.strip() if hasattr(reg_id, 'text') else ''
        call = call.text.strip() if hasattr(call, 'text') else ''
        type_id = type_id.text.strip() if hasattr(type_id, 'text') else ''
        type_desc = type_desc.text.strip() if hasattr(type_desc, 'text') else ''
            
        return [ret_hexid, reg_id, call, type_id, type_desc]
    else:
        return None

##################################################################################################
#
#
#
##################################################################################################

class SBSMessageDB():
    """
    A class to encapsulate a database to store SBS messages from adsbhub.com
    """

    def __init__(self, db_path, db_name='sbsmessages.db',verbose=False):
        """
        Create a database instance

        Parameters:
        db_path         : path to the location of the database
        db_name         : name to use, default sbsmessages.db

        """
        self.db_path = os.path.expanduser(db_path)
        self.db_name = db_name
        db_full_name = os.path.join(self.db_path, self.db_name)
        if verbose:
            print(f'opening database {db_full_name}')
        con = sqlite3.connect(db_full_name)
        self.dbhandle = con
        sbs_field_list = ['message_type', 'transmission_type', 'session_id', 'aircraft_id',
                      'hex_ident', 'flight_id', 'date_message_generated',
                      'time_message_generated', 'date_message_logged', 'time_message_logged',
                      'call_sign', 'altitude', 'ground_speed', 'track', 'latitude',
                      'longitude', 'vertical_rate', 'squawk', 'alert_squawk_change',
                      'emergency', 'spi_ident', 'ss_on_ground']

        con.execute('pragma journal_mode=wal')

        fldlist = ' VARCHAR,'.join(sbs_field_list)

        con.execute(f'CREATE TABLE if not exists sbsmessages({fldlist})')
        self._commitDatabase()

    def _commitDatabase(self):
        """
        Commit the db. This function exists so we can do lazy writes
        """
        self.dbhandle.commit()
        try:
            self.dbhandle.execute('pragma wal_checkpoint(TRUNCATE)')
        except Exception:
            self.dbhandle.execute('pragma wal_checkpoint(PASSIVE)')
        return 

    def closeDatabase(self):
        """
        Close the database, making sure we commit any pending updates
        """

        if self.dbhandle:
            self._commitDatabase()
            self.dbhandle.close()
            self.dbhandle = None
        return 

##################################################################################################
#
#
#
##################################################################################################

class AircraftDB():
    """
    A class to handle aircraft the registration details database
    """

    def __init__(self, db_path, db_name='aircraft.db',verbose=False):
        """
        Create a database instance

        Parameters:
        db_path         : path to the location of the database
        db_name         : name to use, default aircraft.db

        """
        self.db_path = os.path.expanduser(db_path)
        self.db_name = db_name
        db_full_name = os.path.join(self.db_path, self.db_name)
        if verbose:
            print(f'opening database {db_full_name}')
        con = sqlite3.connect(db_full_name)
        self.dbhandle = con
        con.execute('pragma journal_mode=wal')
        con.execute('CREATE TABLE if not exists aircraft(hex_ident VARCHAR UNIQUE, ' \
                    'reg_id VARCHAR, call_sign VARCHAR, type_code VARCHAR, type_desc VARCHAR)')
        self._commitDatabase()

        self.checkForMissingTypes()

    def _commitDatabase(self):
        """
        Commit the db. This function exists so we can do lazy writes
        """
        self.dbhandle.commit()
        try:
            self.dbhandle.execute('pragma wal_checkpoint(TRUNCATE)')
        except Exception:
            self.dbhandle.execute('pragma wal_checkpoint(PASSIVE)')
        return 

    def closeDatabase(self):
        """
        Close the database, making sure we commit any pending updates
        """

        if self.dbhandle:
            self._commitDatabase()
            self.dbhandle.close()
            self.dbhandle = None
        return 

    def checkForMissingTypes(self):
        res = self.dbhandle.execute("select hex_ident, type_code from aircraft where " \
                            "(type_desc='' or type_desc='-') and type_code <>'-' and type_code <> ''").fetchall()
        if res:
            actdb = AircraftTypeDB(self.db_path)
            for rw in res:
                hex_ident = rw[0]
                type_code = rw[1]

                type_desc = actdb.getType(type_code)
                if  type_desc:
                    self.dbhandle.execute('update aircraft set type_desc=? where hex_ident=?',
                        (type_desc, hex_ident,))
                else:
                    matches=self.dbhandle.execute("select type_desc from aircraft where " \
                                "type_code=? and type_desc !='' and type_desc != '-' and type_desc is not Null limit 1",
                                (type_code,)).fetchone()
                    if matches:
                        type_desc = matches[0]
                    else:
                        type_desc = getDescFromAviationFanatic(type_code)
                if type_desc and type_desc !='':
                    self.dbhandle.execute('update aircraft set type_desc=? where hex_ident=?',
                        (type_desc, hex_ident,))
                actdb.addType(type_code, type_desc)
            actdb.closeDatabase()
        return 

    def fixupCallSign(self, call_sign, reg_id):
        if call_sign and len(call_sign.strip()) > 1:
            return call_sign
        call_sign = reg_id.replace('-','')
        return call_sign

    def addAircraft(self, hex_ident, reg_id=None, call_sign=None, type_code=None, type_desc=None):

        res = self.dbhandle.execute('select call_sign from aircraft where hex_ident=?',(hex_ident,)).fetchone()
        if res:
            # theres already an entry for this one
            return None
        
        if not call_sign:
            hex_ident, reg_id, call_sign, type_code, type_desc = getAircraftDetailsFromBlackswan(hex_ident)
        if type_code:
            if not type_desc or type_desc.strip('-') == '':
                actdb = AircraftTypeDB(self.db_path)
                type_desc = actdb.getType(type_code)
                actdb.closeDatabase()
            if not type_desc or type_desc.strip('-') == '':
                type_desc = getDescFromAviationFanatic(type_code)
        type_code = '' if not type_code else type_code
        type_desc = '' if not type_desc else type_desc
        call_sign = self.fixupCallSign(call_sign, reg_id)
        for retry in range(10):
            try:
                self.dbhandle.execute('insert or replace into aircraft values (?,?,?,?,?)', 
                                    (hex_ident.upper(), reg_id, call_sign, type_code, type_desc))
                self._commitDatabase()
                actdb = AircraftTypeDB(self.db_path)
                actdb.addType(type_code, type_desc)
                actdb.closeDatabase()
                return (hex_ident.upper(), reg_id, call_sign, type_code, type_desc)
            except sqlite3.OperationalError as e:
                print(f'failed to insert {hex_ident}, try {retry+1}/10')
                print(f'reason: {e}')
                sleep(1)
            except Exception as e:
                print(f'unable to insert {hex_ident} into database')
                print(f'reason: {e}')
                return None
        print(f'unable to add {hex_ident} after ten tries')
        return None

    def getAircraft(self, hex_ident=None, reg_id=None, call_sign=None, req_field=None):
        res = None
        if hex_ident:
            res = self.dbhandle.execute('select hex_ident, reg_id, call_sign, type_code, type_desc ' \
                                        'from aircraft where hex_ident=?', (hex_ident.upper(),)).fetchone()
        elif call_sign:
            res = self.dbhandle.execute('select hex_ident, reg_id, call_sign, type_code, type_desc ' \
                                        'from aircraft where call_sign=?', (call_sign,)).fetchone()
        elif reg_id:
            res = self.dbhandle.execute('select hex_ident, reg_id, call_sign, type_code, type_desc ' \
                                        'from aircraft where reg_id=?', (reg_id,)).fetchone()
        else:
            print('must pass one of hex_ident, call_sign or reg_id')
            return res
        if not res or len(res) == 0: 
            res = self.addAircraft(hex_ident)
        return res if res else None

    def updateAircraftDesc(self, type_desc, call_sign=None, reg_id=None, hex_ident=None):
        if call_sign:
            self.dbhandle.execute('update aircraft set type_desc=? where call_sign=?',(type_desc, call_sign,))
        elif reg_id:
            self.dbhandle.execute('update aircraft set type_desc=? where reg_id=?',(type_desc, reg_id,))
        elif hex_ident:
            self.dbhandle.execute('update aircraft set type_desc=? where hex_ident=?',(type_desc, hex_ident,))
        self._commitDatabase()
        return 

    def updateRegId(self, hex_ident, reg_id):
        self.dbhandle.execute('update aircraft set reg_id=? where hex_ident=?',(reg_id, hex_ident))
        self._commitDatabase()

    def updateCallsign(self, hex_ident, call_sign):
        self.dbhandle.execute('update aircraft set call_sign=? where hex_ident=?',(call_sign, hex_ident))
        self._commitDatabase()

    def getRegId(self, hex_ident):
        res = self.dbhandle.execute('select reg_id from aircraft where hex_ident=?',(hex_ident,)).fetchone()
        if res: 
            return res[0]
        else:
            return None

    def asDataframe(self):
        res = self.dbhandle.execute('select * from aircraft').fetchall()
        df = pd.DataFrame(res, columns=['hex_ident','reg_id','call_sign','type_code','type_desc'])
        df = df.set_index('hex_ident')
        return df

##################################################################################################
#
#
#
##################################################################################################

class FlightDB():
    """
    A class to encapsulate a database to store flight details - callsign, from, to
    """

    def __init__(self, db_path, db_name='flights.db',verbose=False):
        """
        Create a database instance

        Parameters:
        db_path         : path to the location of the database
        db_name         : name to use, default sbsmessages.db

        """
        self.db_path = os.path.expanduser(db_path)
        self.db_name = db_name
        db_full_name = os.path.join(self.db_path, self.db_name)
        if verbose:
            print(f'opening database {db_full_name}')
        con = sqlite3.connect(db_full_name)
        self.dbhandle = con
        con.execute('pragma journal_mode=wal')

        self.acdb = AircraftDB(db_path)

        flds = ['call_sign','origin','destination','origin_name','dest_name']
        fldlist = ' VARCHAR,'.join(flds) + ' VARCHAR'

        con.execute(f'CREATE TABLE if not exists flights({fldlist})')
        self._commitDatabase()

    def _commitDatabase(self):
        """
        Commit the db. This function exists so we can do lazy writes
        """
        self.dbhandle.commit()
        try:
            self.dbhandle.execute('pragma wal_checkpoint(TRUNCATE)')
        except Exception:
            self.dbhandle.execute('pragma wal_checkpoint(PASSIVE)')
        return 

    def closeDatabase(self):
        """
        Close the database, making sure we commit any pending updates
        """

        if self.dbhandle:
            self._commitDatabase()
            self.dbhandle.close()
            self.dbhandle = None
        self.acdb.closeDatabase()
        return 

    def addRouteDetails(self, reg_id, call_sign=None):
        """
        Use the FlightData api to get the most recent flight details for the aircraft using
        its tail number / reg id. 
        A route may be flown by more than one aircraft, however the route callsign won't change. 
        So we store data using the callsign. 
        """

        if call_sign:
            res = self.dbhandle.execute('select origin, destination, origin_name, ' \
                                        'dest_name from flights where call_sign=?', (call_sign,)).fetchone()
            if res:
                return res

        # default return codes
        origin = 'N'
        origin_name = 'A'
        destination = 'N'
        dest_name = 'A'
        callsign = None

        # setup and call the FlightData API
        api = FlightData()
        routelist = []
        if reg_id:
            routelist = api.get_history_by_tail_number(reg_id)

        # if reg_id was none, or the api call failed, routelist will be blank
        if routelist:
            # not all values are guaranteed so we need to test each one
            # select the live flight
            liveroute = [x for x in routelist if x['status']['live'] is  True]
            if liveroute:
                origin_airport = liveroute[0]['airport']['origin']
                if origin_airport != 'None':
                    try:
                        origin = liveroute[0]['airport']['origin']['code']['iata']
                    except Exception:
                        pass
                    try:
                        origin_name = liveroute[0]['airport']['origin']['position']['region']['city']
                    except Exception:
                        pass
                dest_airport = liveroute[0]['airport']['destination']
                if dest_airport != 'None':
                    try:
                        destination = liveroute[0]['airport']['destination']['code']['iata']
                    except Exception:
                        pass
                    try:
                        dest_name = liveroute[0]['airport']['destination']['position']['region']['city']
                    except Exception:
                        pass
                if liveroute[0]['identification'] != 'None':
                    try:
                        callsign = liveroute[0]['identification']['callsign']
                    except Exception:
                        pass
                if callsign:
                    self.addRoute(callsign, origin, destination, origin_name, dest_name)
        return (origin, destination, origin_name, dest_name)

    def addRoute(self, call_sign, origin, destination, origin_name, dest_name):
        """
        Add a route to the database, assuming we know the details already
        """
        res = self.dbhandle.execute('insert or replace into flights values(?,?,?,?,?)',
                                     (call_sign, origin, destination, origin_name, dest_name,))
        self._commitDatabase()
        return res.fetchone()

    def getRoute(self, call_sign, hex_ident):
        """
        Get route details given a callsign. If this fails, use the reg_id to find the route
        details from the FlightData API
        """
        res = self.dbhandle.execute('select origin, destination, origin_name, dest_name from flights where call_sign=?', 
                                    (call_sign,)).fetchone()
        if res:
            return res
        else:
            print('route not in database, finding it')
            reg_id = self.acdb.getRegId(hex_ident)
            res = self.addRouteDetails(reg_id)
            return res

    def getOrigin(self, call_sign, hex_ident, fullname=False):
        res = self.getRoute(call_sign, hex_ident)
        if res:
            retval = f'{res[0]}/{res[2]}' if fullname else res[0]
            return retval
        else:
            return None

    def getDestination(self, call_sign, hex_ident, fullname=False):

        res = self.getRoute(call_sign, hex_ident)
        if res:
            retval = f'{res[1]}/{res[3]}' if fullname else res[1]
            return retval
        else:
            return None

    def asDataframe(self):
        res = self.dbhandle.execute('select * from flights').fetchall()
        flds = ['call_sign','origin','destination','origin_name','dest_name']
        df = pd.DataFrame(res, columns=flds)
        df = df.set_index('call_sign')
        return df


##################################################################################################
#
#
#
##################################################################################################

class LocalDB():
    """
    A class to handle aircraft the registration details database
    """

    def __init__(self, db_path, db_name='localadsb.db',verbose=False):
        """
        Create a database instance

        Parameters:
        db_path         : path to the location of the database
        db_name         : name to use

        """
        self.db_path = os.path.expanduser(db_path)
        self.db_name = db_name
        db_full_name = os.path.join(self.db_path, self.db_name)
        if verbose:
            print(f'opening database {db_full_name}')
        con = sqlite3.connect(db_full_name)
        self.dbhandle = con
        con.execute('pragma journal_mode=wal')
        flds = ['call_sign','hex_ident','dt_logged','latitude','longitude','ground_speed','track',
                'altitude','vertical_rate','last_upd','reg_id','type_desc','origin','destination',
                'origin_name','dest_name']
        fldlist = ' VARCHAR,'.join(flds) + ' VARCHAR'

        con.execute(f'CREATE TABLE if not exists localmessages({fldlist})')
        self._commitDatabase()
        return 

    def _commitDatabase(self):
        """
        Commit the db. This function exists so we can do lazy writes
        """
        self.dbhandle.commit()
        try:
            self.dbhandle.execute('pragma wal_checkpoint(TRUNCATE)')
        except Exception:
            self.dbhandle.execute('pragma wal_checkpoint(PASSIVE)')
        return 

    def closeDatabase(self):
        """
        Close the database, making sure we commit any pending updates
        """

        if self.dbhandle:
            self._commitDatabase()
            self.dbhandle.close()
            self.dbhandle = None
        return 

    def addData(self, rawdata):
        rawdata.to_sql('sbsmessages', self.dbhandle, if_exists='append', index=False)
        return 

    def getData(self, lookbackdt):
        res = self.dbhandle.execute(f'select distinct * from sbsmessages where last_upd > ?)', 
                                    (lookbackdt.timestamp(),)).fetchall()
        return res
    
##################################################################################################
#
#
#
##################################################################################################

class AircraftTypeDB():
    """
    A class to handle aircraft the registration details database
    """

    def __init__(self, db_path, db_name='types.db',verbose=False):
        """
        Create a database instance

        Parameters:
        db_path         : path to the location of the database
        db_name         : name to use, default types.db

        """
        self.db_path = os.path.expanduser(db_path)
        self.db_name = db_name
        db_full_name = os.path.join(self.db_path, self.db_name)
        if verbose:
            print(f'opening database {db_full_name}')
        con = sqlite3.connect(db_full_name)
        self.dbhandle = con
        con.execute('pragma journal_mode=wal')
        con.execute('CREATE TABLE if not exists types(type_code VARCHAR UNIQUE, type_desc VARCHAR)')
        self._commitDatabase()

    def _commitDatabase(self):
        """
        Commit the db. This function exists so we can do lazy writes
        """
        self.dbhandle.commit()
        try:
            self.dbhandle.execute('pragma wal_checkpoint(TRUNCATE)')
        except Exception:
            self.dbhandle.execute('pragma wal_checkpoint(PASSIVE)')
        return 

    def closeDatabase(self):
        """
        Close the database, making sure we commit any pending updates
        """

        if self.dbhandle:
            self._commitDatabase()
            self.dbhandle.close()
            self.dbhandle = None
        return 

    def addType(self, type_code, type_desc, force=False):
        """
        Add a type and type-code the database. 
        """
        if not type_code or type_code.strip('-') =='' or not type_desc or type_desc.strip('-') =='':
            return False
        if force:
            self.dbhandle.execute('insert or replace into types values(?,?)',(type_code, type_desc,))
        else:
            self.dbhandle.execute('insert or ignore into types values(?,?)',(type_code, type_desc,))
        return True

    def addTypeByRegId(self, reg_id):
        """
        Add a type and type-code the database using the reg-id and FlightAPI. 
        """
        if not reg_id or reg_id.strip('-') =='':
            return None, 'Unknown'
        api = FlightData()
        jsondata = api.get_info_by_tail_number(reg_id)
        if not jsondata:
            return None, 'Unknown'
        else:
            type_code = jsondata['model']['code']
            type_desc = jsondata['model']['text']
            self.addType(type_code, type_desc)
            return type_code, type_desc

    def delType(self, type_code):
        """
        Remove a type from the database given its type_code. 
        """
        if not type_code or type_code.strip('-') =='':
            return False
        self.dbhandle.execute('delete from types where type_code=?',(type_code,))
        self._commitDatabase()
        return True
    
    def getType(self, type_code):
        """
        Retrieve a type description given a type_code. 
        Returns None if not in the database.
        """
        res = self.dbhandle.execute('select type_desc from types where type_code=?',(type_code,)).fetchone()
        return res[0] if res else None

    def loadFromAircraftDB(self):
        """
        Populate the types database with known types from the Aircraft DB. 
        Only the first instance of any type will be inserted.
        """
        acdb = AircraftDB(self.db_path)
        res = acdb.dbhandle.execute('select distinct type_code from aircraft').fetchall()
        for actype in res:
            desc = acdb.dbhandle.execute("select distinct type_desc from aircraft where type_code=? and " \
                                            "type_desc != '' and type_desc != '-' and type_desc is not Null limit 1",(actype[0],)).fetchone()

            sts = self.addType(actype[0], desc[0])

        acdb.closeDatabase()
        self._commitDatabase()

##################################################################################################
#
#
#
##################################################################################################

if __name__ == '__main__':
    
    datadir, logdir, lookback, lat, lon, dist, jsondir, _, _ = getConfig()

    arg_parser = argparse.ArgumentParser(description="Maintain databases.")

    arg_parser.add_argument('action', metavar='action', type=str,
        help='Action to take.')

    arg_parser.add_argument( '-c', '--call_sign', metavar='call_sign', type=str,
        help="Callsign of the flight")

    arg_parser.add_argument( '-r', '--reg_id', metavar='reg_id', type=str,
        help="Reg ID / tail code of the aircraft")
    
    arg_parser.add_argument( '-x', '--hex_ident', metavar='hex_ident', type=str,
        help="Hex Ident of the aircraft")

    arg_parser.add_argument( '-d', '--type_desc',  metavar='type_desc', type=str,
        help="Type of the aircraft")

    arg_parser.add_argument( '-db', '--database',  metavar='type_desc', type=str,
        help="Type of the aircraft")

    dtstr = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
    
    cml_args = arg_parser.parse_args()

    action = cml_args.action.upper()

    if action == 'MAINT':
        if cml_args.type_desc:
            db = AircraftDB(os.path.expanduser(datadir))
            if cml_args.call_sign:
                print(f'setting type to "{cml_args.type_desc}" with call_sign {cml_args.call_sign}')
                db.updateAircraftDesc(cml_args.type_desc, call_sign=cml_args.call_sign)
            elif cml_args.reg_id:
                print(f'setting type to "{cml_args.type_desc}" with reg_id {cml_args.reg_id}')
                db.updateAircraftDesc(cml_args.type_desc, reg_id=cml_args.reg_id)
            elif cml_args.hex_ident:
                print(f'setting type to "{cml_args.type_desc}" with hex_ident {cml_args.hex_ident}')
                db.updateAircraftDesc(cml_args.type_desc, hex_ident=cml_args.hex_ident)
            db.closeDatabase()
    elif action == 'CHECK':
        if cml_args.database and cml_args.database == 'aircraft':
            db = AircraftDB(os.path.expanduser(datadir))
            sqlstr = "select * from aircraft where type_desc='-' or type_desc='' or type_desc is Null or "\
                "reg_id='-' or reg_id='' or reg_id is Null"
            res = db.dbhandle.execute(sqlstr).fetchall()
            df = pd.DataFrame(res, columns=['hex_ident', 'reg_id', 'call_sign', 'type_code', 'type_desc'])
            df = df.drop_duplicates()
            print(df)
            df.to_csv(os.path.join(datadir,'missingdata.csv'), index=False)

    elif action == 'FIXALL':
        if cml_args.database and cml_args.database == 'aircraft':
            db = AircraftDB(os.path.expanduser(datadir))
            if os.path.isfile(os.path.join(datadir,'updates.csv')):
                lis = open(os.path.join(datadir,'updates.csv'),'r').readlines()
                for li in lis:
                    if 'hex_ident' in li:
                        continue
                    hex_ident, reg_id, call_sign, type_code, type_desc = li.strip().split(',')
                    sqlstr = 'update aircraft set '
                    if reg_id.strip() != '':
                        sqlstr += f"reg_id='{reg_id}',"
                    if call_sign.strip() != '':
                        sqlstr += f"call_sign='{call_sign}',"
                    if type_code.strip() != '':
                        sqlstr += f"type_code='{type_code}',"
                    if type_desc.strip() != '':
                        sqlstr += f"type_desc='{type_desc}',"
                    sqlstr = sqlstr[:-1] + f" where hex_ident = '{hex_ident}'"
                    print(sqlstr)
                    res = db.dbhandle.execute(sqlstr)
                os.rename(os.path.join(datadir,'updates.csv'),os.path.join(datadir,'updates',f'updates-{dtstr}.csv') )
            db.closeDatabase()

            # When the database is opened, any missing type_descs are updated, if the 
            # type_code is already in the database. So open and close the DB to force this to run
            db = AircraftDB(os.path.expanduser(datadir))
            db.closeDatabase()
