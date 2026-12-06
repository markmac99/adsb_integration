import os
from flask import Flask
from functools import wraps
from flask import request, abort
import pandas as pd

from localAdsbData import getLatestData
from remoteAdsbData import getNearby
from utils import getConfig
from adsbDatabases import AircraftDB, FlightDB

app = Flask(__name__)

print('got here')

keys =[]
here = os.path.split(__file__)[0]
keyfile = os.path.expanduser(os.path.join(here, 'adsbapi.keys'))
if os.path.isfile(keyfile):
    lis = open(keyfile, 'r').readlines()
    for k in lis:
        k, _ = k.split(',')
        keys.append(k)

print('loaded keys')
cfgfile = os.path.join(here, '..','adsbcapture.ini')
datadir, logdir, lookback, lat, lon, dist, jsondir, _, _ = getConfig(cfgfile)

def require_appkey(view_function):
    @wraps(view_function)
    # the new, post-decoration function. Note *args and **kwargs here.
    def decorated_function(*args, **kwargs):
        if request.headers.get('x-api-key') and request.headers.get('x-api-key') in keys:
            return view_function(*args, **kwargs)
        else:
            abort(401)
    return decorated_function


@app.route('/values')
@require_appkey
def get_values():
    res1 = getNearby(lat, lon, dist, datadir)
    res2 = getLatestData(jsondir)
    combi = pd.concat([res1, res2])
    sorteddata = combi.sort_values(by=['hex_ident', 'dt_logged'], ascending=False)
    mergeddata = sorteddata.drop_duplicates(subset=['hex_ident'], keep='first')

    # set the aircraft type
    aircraftdb = AircraftDB(datadir)
    mergeddata['aircraft_id'] = [aircraftdb.getAircraftType(x) for x in mergeddata.hex_ident]
    aircraftdb.closeDatabase()

    mergeddata = mergeddata.sort_values(by=['dt_logged'], ascending=False)

    # set the origin and dest
    flightdb = FlightDB(datadir)
    mergeddata['from'] = [flightdb.getOrigin(x) for x in mergeddata.call_sign]
    mergeddata['to'] = [flightdb.getDestination(x) for x in mergeddata.call_sign]
    flightdb.closeDatabase()

    jsd = mergeddata.to_json(date_format='iso', orient='records')
    return jsd



@app.route('/')
def show_info():
    return 'usage: url?/values'
