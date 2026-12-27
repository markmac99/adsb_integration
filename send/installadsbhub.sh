#!/bin/bash

# copyright Mark McIntyre, 2023-


here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here

sudo cp asdbhub.sh /usr/bin
sudo cp adsbhub.service /etc/systemd/system/
sudo systemctl enable adsbhub
sudo systemctl daemon-reload
sudo systemctl start adsbhub
