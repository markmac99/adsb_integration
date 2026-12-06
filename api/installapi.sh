#!/bin/bash

# copyright Mark McIntyre, 2023-


here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here

sudo cp adsbapi.service /etc/systemd/system/
sudo systemctl enable adsbapi
sudo systemctl daemon-reload
sudo systemctl start adsbapi

# and add the crontab for the local Json dude