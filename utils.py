# copyright 2026 Mark McIntyre

# Various utilities

import datetime
import logging
import logging.handlers
import os
import sys
import configparser
import math
import numpy as np


adsblog = logging.getLogger("remoteadsb")
adsblog.setLevel(logging.INFO)


def setupLogging(logdir, logprefix):
    reporttime = datetime.datetime.now(tz=datetime.timezone.utc)
    nowstr = reporttime.strftime('%Y%m%d-%H%M%S')
    logfilename = os.path.join(logdir, f'{logprefix}-{nowstr}.log')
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
    return 


def getConfig(cfgfile=None):
    cfg = configparser.ConfigParser()
    if not cfgfile:
        here = os.path.split(__file__)[0]
        cfgfile = os.path.join(here, 'adsbcapture.ini')
    if not os.path.isfile(cfgfile):
        print('unable to load config file', cfgfile)
        exit(0)
    cfg.read(cfgfile)

    datadir = os.path.expanduser(cfg['datastore']['data'])
    logdir = os.path.expanduser(cfg['datastore']['logs'])

    jsondir = cfg['localsource']['jsondir']
    lookback = int(cfg['localsource']['lookback'])/60

    lat = float(cfg['location']['lat'])
    lon = float(cfg['location']['lon'])
    dist = float(cfg['location']['dist'])

    hostname = cfg['datasource']['hostname']
    port = int(cfg['datasource']['port'])

    return datadir, logdir, lookback, lat, lon, dist, jsondir, hostname, port


def degreesToCardinal(d):
    if np.isnan(d):
        return 'N/A'
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    ix = int((d + 11.25)/22.5)
    return dirs[ix % 16]


def distanceBetween(origin, destination):
    lat1, lon1 = origin
    lat2, lon2 = destination
    radius = 6371 # km

    if np.isnan(lat1) or np.isnan(lat2) or np.isnan(lon1) or np.isnan(lon2):
        return 0

    dlat = math.radians(lat2-lat1)
    dlon = math.radians(lon2-lon1)
    a = math.sin(dlat/2) * math.sin(dlat/2) + math.cos(math.radians(lat1)) \
        * math.cos(math.radians(lat2)) * math.sin(dlon/2) * math.sin(dlon/2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    d = radius * c

    return round(d,1)


def bearingTo(origin, destination):
    lat1, lon1 = origin
    lat2, lon2 = destination

    if np.isnan(lat1) or np.isnan(lat2) or np.isnan(lon1) or np.isnan(lon2):
        return 'N/A'
    
    dLon = (lon2 - lon1)
    x = math.cos(math.radians(lat2)) * math.sin(math.radians(dLon))
    y = math.cos(math.radians(lat1)) * math.sin(math.radians(lat2)) - math.sin(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.cos(math.radians(dLon))
    brng = np.arctan2(x,y)
    brng = np.degrees(brng)
    if brng < 0: 
        brng = 360 + brng
    return degreesToCardinal(float(brng))
