#!/bin/bash

# copyright Mark McIntyre, 2026

# Bash script to capture data from ADSBHUB to a datestamped file.
# Separately I process this into a database. 

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

export PYTHONPATH=${here}/..:${here}
python $here/adsbCapture.py -c $here/../adsbcapture.ini
