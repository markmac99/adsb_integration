import os
from flask import Flask
from functools import wraps
from flask import request, abort
import pandas as pd

from localAdsbData import getLatestData
from remoteAdsbData import getNearby
from utils import getConfig, distanceBetween, bearingTo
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
    loclat = request.args.get('lat', default=lat, type=float)
    loclon = request.args.get('lon', default=lon, type=float)
    locdist = request.args.get('dist', default=dist, type=float)
    maxrows = request.args.get('maxrows', default=25, type=int)

    print('request received', lat, lon, dist, maxrows)

    res1 = getNearby(loclat, loclon, locdist, datadir)
    print('getting latest data')
    res2 = getLatestData(datadir, jsondir)
    print('merging')
    if res2 is not None and res1 is not None:
        combi = pd.concat([res1, res2])
    elif res2 is not None:
        combi = res2
    else:
        combi = res1

    if combi is not None and len(combi) > 0:
        sorteddata = combi.sort_values(by=['hex_ident', 'dt_logged'], ascending=False)
        mergeddata = sorteddata.drop_duplicates(subset=['hex_ident'], keep='first')
        # sort by timestamp
        mergeddata = mergeddata.sort_values(by=['dt_logged'], ascending=False)

        # select only the first maxrows, to avoid unnecessary retrieval of origin/dest/distance/bearing
        mergeddata = mergeddata.head(maxrows)
        # add the bearing and distance from the observer
        observer = (loclat, loclon)
        mergeddata['dist'] = [distanceBetween(observer, (float(x),float(y))) for x,y in zip(mergeddata.latitude,mergeddata.longitude)]
        mergeddata['bearing'] = [bearingTo(observer, (float(x),float(y))) for x,y in zip(mergeddata.latitude,mergeddata.longitude)]

        mergeddata = mergeddata.sort_values(by=['dist'], ascending=True)

        jsd = mergeddata.to_json(date_format='iso', orient='records')
        return jsd
    else:
        return None


@app.route('/')
def show_info():
    return 'usage: url?/values'
