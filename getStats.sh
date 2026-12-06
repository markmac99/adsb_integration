#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to capture data from ADSBHUB to a datestamped file.
# Separately I process this into a database. 

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

sqlite3 ~/adsb/aircraft.db  "select count(*) as Aircraft from aircraft"
sqlite3 ~/adsb/flights.db  "select count(*) as Flights from flights"
sqlite3 ~/adsb/sbsmessages.db  "select count(*) as Messages from sbsmessages"

