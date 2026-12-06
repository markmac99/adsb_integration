# copyright 2026 Mark McIntyre

# Various utilities

import datetime
import logging
import logging.handlers
import os
import sys
import configparser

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
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    ix = int((d + 11.25)/22.5)
    return dirs[ix % 16]
