#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to check the status of adsbcapture
# and restart it if it has stalled (record count hasn't increased for a few minutes)

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

source <(grep = $here/adsbcapture.ini | sed 's/ *= */=/g')

$here/routineMaintenance.sh

# apply any pending updates
$here/maintenance.sh FIXALL -db aircraft

# create a report of any new bad data
$here/maintenance.sh CHECK -db aircraft

currcount=$(sqlite3 $data/sbsmessages.db "select count(*) from sbsmessages")
lastcount=$(cat $data/lastcount.txt)

if [ $currcount -le $lastcount ]; then 
    echo "adsbcapture seems to have stalled"
    sudo systemctl stop adsbcapture
    sleep 30
    sudo systemctl start adsbcapture
fi
echo $currcount > $data/lastcount.txt