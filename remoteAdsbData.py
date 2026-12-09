# copyright Mark McIntyre, 2027

# Python script to extract aircraft within a specific search window

import datetime
import os
import pandas as pd
import numpy as np
from time import sleep
import logging

from adsbDatabases import SBSMessageDB
from utils import getConfig, setupLogging, degreesToCardinal

adsblog = logging.getLogger("remoteadsb")
adsblog.setLevel(logging.INFO)

# Earth circumference is 40,000 km more or less
EARTHDIA = 40000


def getNearby(lat, lon, dist, datadir, when=None, lookback=10):
    if not when:
        when = datetime.datetime.now(tz=datetime.timezone.utc)
        dtstr = datetime.datetime.now(tz=datetime.timezone.utc).strftime('%Y%m%d')
    else:
        dtstr = when.strftime('%Y%m%d')
    # convert dist to degrees at the given latitude
    nsdeg = dist / EARTHDIA * 360 
    if lat < 85:
        ewdeg = nsdeg / np.cos(np.deg2rad(lat))
    else: 
        ewdeg = 45

    westmost = lon - ewdeg
    eastmost = lon + ewdeg
    northmost = lat + nsdeg
    southmost = lat - nsdeg
    wherestr = f'cast(latitude as real) > {southmost} and cast(latitude as real) < {northmost} and ' \
        f'cast(longitude as real) > {westmost} and cast(longitude as real) < {eastmost}'

    fldlist = ['aircraft_id', 'hex_ident', 'flight_id', 'date_message_logged', 'time_message_logged',
                        'call_sign', 'altitude', 'ground_speed', 'track', 'latitude',
                        'longitude', 'vertical_rate']

    selflds = ','.join(fldlist)
    
    db = SBSMessageDB(datadir)
    res = db.dbhandle.execute(f'select {selflds} from sbsmessages where {wherestr}')
    filtdf = pd.DataFrame(res, columns=fldlist)
    db.closeDatabase()
    resdf = pd.DataFrame()
    if len(filtdf)  > 0: 
        filtdf['dt_logged'] = [datetime.datetime.strptime(f'{x}_{y}','%Y/%m/%d_%H:%M:%S.%f').timestamp()
                                for x,y in zip(filtdf.date_message_logged,filtdf.time_message_logged)]
        lookback = int(lookback)
        for i in range(lookback, lookback*10):
            testtime = when - datetime.timedelta(minutes=i)
            resdf = filtdf[filtdf.dt_logged > testtime.timestamp()]
            if len(resdf) > 0:
                print('got some data from adsbhub')
                break
            i = i+1
        if 'call_sign' in resdf and 'dt_logged' in resdf:
            resdf = resdf.dropna(subset=['call_sign', 'dt_logged'])
        resdf['track'] = [degreesToCardinal(float(x)) for x in resdf.track]
        resdf['last_upd'] = [datetime.datetime.fromtimestamp(x) for x in resdf.dt_logged]
        resdf = resdf.drop(columns=['date_message_logged','time_message_logged'])
        resdf = resdf.sort_values(by=['last_upd'], ascending=True)
    return resdf

    

if __name__ == '__main__':

    datadir, logdir, lookback, lat, lon, dist, _, _, _ = getConfig()

    os.makedirs(datadir, exist_ok=True)    
    os.makedirs(logdir, exist_ok=True)    

    setupLogging(logdir, 'remoteadsb')

    when = datetime.datetime.now(tz=datetime.timezone.utc)

    print('fetching data...')
    res = getNearby(lat, lon, dist, datadir, when, lookback)

    print('callsign  ident   lati  longi  alti  altchg knots  bear  last upd')
    for _, rw in res.iterrows():
        latitude = float(rw.latitude)
        longitude = float(rw.longitude)
        altitude = float(rw.altitude)
        vertical_rate = float(rw.vertical_rate)
        ground_speed = float(rw.ground_speed)
        track = rw.track
        print(f'{rw.call_sign:<8s} {rw.hex_ident:<7s} {latitude:>6.2f} {longitude:>6.2f}  '\
                f'{altitude:>5.0f} {vertical_rate:>5.0f} {ground_speed:>5.0f}, ' \
                f'{track:>4s} {rw.last_upd}')
