#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to capture data from ADSBHUB to a datestamped file.
# Separately I process this into a database. 

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

source <(grep = $here/adsbcapture.ini | sed 's/ *= */=/g')
dtstr=$(date +%Y/%m/%d)

# This should be run about 1am so theres always an hour of today's messages in the database

# Stop the service and purge older messages
sudo systemctl stop adsbcapture
sqlite3 $data/sbsmessages.db "delete from sbsmessages where date_message_generated < '${dtstr}'"

# backup the aircraft and flights databases. The SBS messages are transient and dont need backed up
mkdir -p ~/backups/adsb
bkpdt=$(date +%Y%m%d)
cp $data/aircraft.db ~/backups/adsb/aircraft-${bkpdt}.db
cp $data/flights.db ~/backups/adsb/flights-${bkpdt}.db
find ~/backups/adsb -name "*.db" -mtime +60 -delete

# wait and hten restart the service. 
sleep 30
sudo systemctl start adsbcapture