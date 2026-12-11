#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to check the status of adsbcapture
# and restart it if it has stalled (record count hasn't increased for a few minutes)

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

source <(grep = $here/adsbcapture.ini | sed 's/ *= */=/g')

python ~/source/adsbhub/adsbDatabases.py "$@"