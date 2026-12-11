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

# stop the service, purge older data, pause to allow the socket to be released
# then restart the service
# This should be run about 1am so theres always an hour of today's messages in the database
sudo systemctl stop adsbcapture
sqlite3 $data/sbsmessages.db "delete from sbsmessages where date_message_generated < '${dtstr}'"
sleep 30
sudo systemctl start adsbcapture