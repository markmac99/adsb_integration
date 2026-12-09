#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to capture data from ADSBHUB to a datestamped file.
# Separately I process this into a database. 

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

dtstr=$(date +%Y/%m/%d)

# this pulls in both local and remote data
sudo systemctl stop adsbcapture
sqlite3 ~/adsb/sbsmessages.db "delete from sbsmessages where date_message_generated < '${dtstr}'"
sudo systemctl start adsbcapture