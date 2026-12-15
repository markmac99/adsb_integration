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
from localAdsbData import getLatestData
from adsbDatabases import AircraftDB, FlightDB
from utils import getConfig, degreesToCardinal, distanceBetween, bearingTo

adsblog = logging.getLogger("localadsb")


if __name__ == '__main__':

    datadir, logdir, lookback, lat, lon, dist, jsondir, _, _ = getConfig()

    os.makedirs(datadir, exist_ok=True)    
    os.makedirs(logdir, exist_ok=True)    

    #setupLogging(logdir, 'localadsb')
    #adsblog.info('starting...')

    res1 = getNearby(lat, lon, dist, datadir)
    res2 = getLatestData(datadir, jsondir)
    if res2 is not None and res1 is not None:
        combi = pd.concat([res1, res2])
    elif res2 is not None:
        combi = res2
    else:
        combi = res1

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
    #adsblog.info('....done')
