#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to capture data from ADSBHUB to a datestamped file.
# Separately I process this into a database. 

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

python -c << EOD
from adsbDatabases import AircraftDB, AircraftTypeDB, FlightDB, LocalDB, SBSMessageDB

db = AircraftDB('~/adsb')
res = db.dbhandle.execute("select count(*) from aircraft").fetchone()
planecount = res[0]
db.closeDatabase()

db = AircraftTypeDB('~/adsb')
res = db.dbhandle.execute("select count(*) from types").fetchone()
typecount = res[0]
db.closeDatabase()

db = FlightDB('~/adsb')
res = db.dbhandle.execute("select count(*) from flights").fetchone()
flightcount = res[0]
db.closeDatabase()

db = SBSMessageDB('~/adsb')
res = db.dbhandle.execute("select count(*) from sbsmessages").fetchone()
msgcount = res[0]
db.closeDatabase()

db = LocalDB('~/adsb')
res = db.dbhandle.execute("select count(*) from sbsmessages").fetchone()
loccount = res[0]
db.closeDatabase()

print("Stats:")
print(f'Aircraft: {planecount:>10d}')
print(f'Types:    {typecount:>10d}')
print(f'Flights:  {flightcount:>10d}')
print(f'Messages: {msgcount:>10d}')
print(f'Local:    {loccount:>10d}')
EOD