# copyright Mark McIntyre, 2026

# Python script to get local ADSB data from dump1090-fa

# by reading the last json file


import os
import datetime
import logging
import json
import pandas as pd
from math import isnan

from remoteAdsbData import getNearby
from adsbDatabases import AircraftDB, FlightDB, LocalDB, AircraftTypeDB
from utils import getConfig, degreesToCardinal, distanceBetween, bearingTo, setupLogging

adsblog = logging.getLogger("adsblogger")


def getLatestData(dbpath, jsondir='/run/dump1090-fa', reporttime=None, lookback=600):
    adsblog.info('starting local data grab')
    rawdata = getRawData(dbpath, jsondir, reporttime, lookback)
    adsblog.info('got raw data')
    augdata = augmentRawData(dbpath, rawdata)
    adsblog.info('augmented it, returning local data')
    return augdata


def getRawData(dbpath, jsondir='/run/dump1090-fa', reporttime=None, lookback=600):
    if not reporttime:
        reporttime = datetime.datetime.now(tz=datetime.timezone.utc)

    jsondir = os.path.expanduser(jsondir)
    dbpath = os.path.expanduser(dbpath)
    # if receiver.json or aircraft.json is missing, the feed has just started
    if not os.path.isfile(os.path.join(jsondir, 'receiver.json')) or \
        not os.path.isfile(os.path.join(jsondir, 'aircraft.json')):
        return None
    # determine how many historic files there are
    recconfig = json.load(open(os.path.join(jsondir, 'receiver.json'),'r'))
    num_hist = int(recconfig['history'])
    usedlist = []

    # add the live aircraft file
    livedata = json.load(open(os.path.join(jsondir, 'aircraft.json'),'r'))
    usedlist.append(livedata)

    # now load the historic files
    histfiles = [x for x in os.listdir(jsondir) if 'history_' in x]
    checktime = reporttime.timestamp()
    for hf in histfiles:
        jsd = json.load(open(os.path.join(jsondir, hf),'r'))
        if checktime - int(jsd['now']) <= lookback:
            usedlist.append(jsd)
    usedlist = sorted(usedlist, key=lambda k: int(k['now']))

    # go through creating a list of recent aircraft
    reported = {}
    for itm in usedlist:
        datatime = int(itm['now'])
        for aircraft in itm['aircraft']:
            id = aircraft['hex'].strip().upper()
            if id not in reported:
                reported[id] = {}
            if 'flight' in aircraft and aircraft['flight'] != '':
                reported[id]['call_sign'] = aircraft['flight'].strip()
            # We want the latest datset, if possible
            if 'seen_pos' in aircraft:
                lastseen = datatime - float(aircraft['seen_pos'])
                if 'dt_logged' not in reported[id]:
                    reported[id]['dt_logged'] = lastseen
                if lastseen >= reported[id]['dt_logged']:
                    # get the location, speed, direction etc
                    for fld in ['alt_geom','lat','lon','gs','geom_rate', 'track']:
                        if fld in aircraft:
                            reported[id][fld] = degreesToCardinal(aircraft[fld]) if fld=='track' else aircraft[fld]
                    if 'type' in aircraft:
                        reported[id]['type_desc'] = aircraft['type']
                    else:
                        reported[id]['type_desc'] = 'none'
                # if the value wasn't set previously, us the most recent one
                for fld in ['alt_geom','lat','lon','gs','geom_rate']:
                    if fld in aircraft and fld not in reported[id]:
                        reported[id][fld] = aircraft[fld]
                

    df = pd.DataFrame.from_dict(reported, orient='index')
    if len(df) > 0:
        if 'call_sign' in df and 'dt_logged' in df:
            df = df.dropna(subset=['call_sign', 'dt_logged'])

        # rename the columns to match the ADSB data from adsbhub
        mapper = {'lat':'latitude', 'lon':'longitude', 'gs':'ground_speed', 'alt_geom':'altitude', 'geom_rate':'vertical_rate'}
        df = df.rename(columns=mapper)
        df = df.reset_index()
        df = df.rename(columns={'index':'hex_ident'})
        
        # add a lastupd in datetime format
        if 'dt_logged' in df:
            df['dt_logged'] = df.dt_logged.fillna(0)
            df['last_upd'] = [datetime.datetime.fromtimestamp(x) for x in df.dt_logged]
            df = df.sort_values(by=['last_upd'], ascending=True)

        # fill in some blanks
        if 'vertical_rate' in df:
            df['vertical_rate'] = df.vertical_rate.fillna(0)
        else:
            df['vertical_rate'] = [0]*len(df)
        if 'ground_speed' in df:
            df['ground_speed'] = df.ground_speed.fillna(0)
        else:
            df['ground_speed'] = [0]*len(df)
        if 'altitude' in df:
            df['altitude'] = df.altitude.fillna(0)
        else:
            df['altitude'] = [0]*len(df)

        localdb = LocalDB(dbpath)
        localdb.addData(df)
        localdb.closeDatabase()

        return df
    else:
        return None

    
def augmentRawData(dbpath, rawdata):
    if rawdata is not None:
        # merge in the aircraft type and registration
        df = rawdata.set_index('hex_ident')

        acdb = AircraftDB(dbpath)
        acdf = acdb.asDataframe()
        df = df.join(acdf, suffixes=['','_r'])

        if 'call_sign_r' in df:
            df = df.drop(columns=['call_sign_r'])
        if 'type_code' in df:
            df = df.drop(columns=['type_code'])

        df = df.reset_index()

        na_typ = df[df.reg_id.isna()]
        for hex_ident in na_typ.hex_ident:
            res = acdb.addAircraft(hex_ident)
            if res:
                idx = df.index[df.hex_ident == hex_ident]
                df.loc[idx, 'reg_id'] = res[1]
                df.loc[idx, 'type_desc_r'] = res[4]

        acdb.closeDatabase()
        if 'type_desc_r' in df:
            df = df.drop(columns=['type_desc'])
            df = df.rename(columns={'type_desc_r': 'type_desc'})

        actdb = AircraftTypeDB(dbpath)
        na_type_desc = df[df.type_desc.isna()]
        for hex_ident in na_type_desc.hex_ident:
            idx = df.index[df.hex_ident == hex_ident]
            type_code = df.loc[idx, 'type_code']
            type_desc = 'Unknown'
            if not type_code:
                reg_id = df.loc[idx, 'reg_id'].iloc[0]
                type_code, type_desc = actdb.addTypeByRegId(reg_id)
            if type_code and type_desc == 'Unknown':
                type_code = type_code.iloc[0]
                res = actdb.getType(type_code)
                type_desc = res if res else 'Unknown'
            if type_code:
                df.loc[idx, 'type_code'] = type_code
            df.loc[idx, 'type_desc'] = type_desc
        actdb.closeDatabase()

        # merge in the route information where available
        df = df.set_index('call_sign')
        fldb = FlightDB(dbpath)
        fldf = fldb.asDataframe()
        df = df.join(fldf, suffixes=['','_r'])
        df = df.reset_index()

        na_origins = df[df.origin.isna()]
        for reg_id, call_sign in zip(na_origins.reg_id,na_origins.call_sign):
            res = fldb.addRouteDetails(reg_id, call_sign)
            if res:
                idx = df.index[df.call_sign==call_sign]
                df.loc[idx, 'origin'] = res[0]
                df.loc[idx, 'destination'] = res[1]
                df.loc[idx, 'origin_name'] = res[2]
                df.loc[idx, 'dest_name'] = res[3]

        fldb.closeDatabase()

        return df
    else:
        return None


if __name__ == '__main__':

    datadir, logdir, lookback, lat, lon, dist, jsondir, _, _ = getConfig()

    os.makedirs(datadir, exist_ok=True)    
    os.makedirs(logdir, exist_ok=True)    

    setupLogging(logdir, 'localadsb')
    adsblog.info('starting...')

    combi = getLatestData(datadir, jsondir)
    if combi is not None and len(combi) > 0:
        sorteddata = combi.sort_values(by=['hex_ident', 'dt_logged'], ascending=False)
        mergeddata = sorteddata.drop_duplicates(subset=['hex_ident'], keep='first')

        observer = (lat, lon)
        mergeddata['dist'] = [distanceBetween(observer, (float(x),float(y))) for x,y in zip(mergeddata.latitude,mergeddata.longitude)]
        mergeddata['bearing'] = [bearingTo(observer, (float(x),float(y))) for x,y in zip(mergeddata.latitude,mergeddata.longitude)]

        mergeddata = mergeddata.set_index('call_sign')
        mergeddata = mergeddata.sort_values(by=['dt_logged'], ascending=False)

        print(mergeddata)
    else:
        print('nothing to display')
    adsblog.info('....done')
