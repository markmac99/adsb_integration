#!/bin/bash

# copyright Mark McIntyre, 2023-


here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here

sudo cp adsbcapture.service /etc/systemd/system/
sudo systemctl enable adsbcapture
sudo systemctl daemon-reload
sudo systemctl start adsbcapture

# and add the crontab for the local Json dude