#!/bin/bash
here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here

source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

export FLASK_APP=$here/adsbapi.py

export PYTHONPATH=..:.
python -m flask run --host=0.0.0.0 -p 8081 --cert=$here/cert.pem --key=$here/key.pem
