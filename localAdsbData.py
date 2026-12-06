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
from adsbDatabases import AircraftDB
from utils import getConfig, setupLogging, degreesToCardinal

adsblog = logging.getLogger("localadsb")


def getLatestData(jsondir='/run/dump1090-fa', reporttime=None, lookback=600):

    if not reporttime:
        reporttime = datetime.datetime.now(tz=datetime.timezone.utc)
    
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
    adsblog.info(f'reviewing {len(usedlist)} files')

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
                        reported[id]['aircraft_id'] = aircraft['type']
                    else:
                        reported[id]['aircraft_id'] = 'none'
                # if the value wasn't set previously, us the most recent one
                for fld in ['alt_geom','lat','lon','gs','geom_rate']:
                    if fld in aircraft and fld not in reported[id]:
                        reported[id][fld] = aircraft[fld]
                

    df = pd.DataFrame.from_dict(reported, orient='index')
    df = df.dropna(subset=['call_sign', 'dt_logged'])

    # rename the columns to match the ADSB data from adsbhub
    mapper = {'lat':'latitude', 'lon':'longitude', 'gs':'ground_speed', 'alt_geom':'altitude', 'geom_rate':'vertical_rate'}
    df = df.rename(columns=mapper)
    df = df.reset_index()
    df = df.rename(columns={'index':'hex_ident'})
    # add a lastupd in datetime format
    df['last_upd'] = [datetime.datetime.fromtimestamp(x) for x in df.dt_logged]
    df = df.sort_values(by=['last_upd'], ascending=True)

    return df


if __name__ == '__main__':

    datadir, logdir, lookback, lat, lon, dist, jsondir, _, _ = getConfig()
    aircraftdb = AircraftDB(datadir)

    os.makedirs(datadir, exist_ok=True)    
    os.makedirs(logdir, exist_ok=True)    

    setupLogging(logdir, 'localadsb')
    adsblog.info('starting...')

    res1 = getNearby(lat, lon, dist, datadir)
    res2 = getLatestData(jsondir)
    combi = pd.concat([res1, res2])
    sorteddata = combi.sort_values(by=['hex_ident', 'dt_logged'], ascending=False)
    mergeddata = sorteddata.drop_duplicates(subset=['hex_ident'], keep='first')
    mergeddata['aircraft_id'] = [aircraftdb.getAircraftType(x) for x in mergeddata.hex_ident]
    #mergeddata = mergeddata.drop(columns=['hex_ident'])
    mergeddata = mergeddata.set_index('call_sign')
    mergeddata = mergeddata.sort_values(by=['dt_logged'], ascending=False)

    print(mergeddata)
    adsblog.info('....done')
