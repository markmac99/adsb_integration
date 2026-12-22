#!/bin/bash

# This script corrects the Aircraft and Types database for common errors in descriptions of
# mainly Airbus and Boeing aircraft models which sometimes come through as just 'Airbus' or 'Boeing'
# or are sometimes just misdescribed

here="$( cd "$(dirname "$0")" >/dev/null 2>&1 ; pwd -P )"
cd $here
source ~/miniconda3/etc/profile.d/conda.sh
conda activate adsb

source <(grep = $here/adsbcapture.ini | sed 's/ *= */=/g')

sqlite3 $data/aircraft.db << EOD
update aircraft set type_desc = 'Airbus A350-1041' where type_code='A35K' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A330-243' where type_code='A332' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A319-111' where type_code='A319' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A320-941' where type_code='A339' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A350-941' where type_code='A359' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A320-271N' where type_code='A20N' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A321-251NX' where type_code='A21N' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A319-153N' where type_code='A19N' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A319-153N' where type_code='A19N' and type_desc='Airbus';
update aircraft set type_desc = 'Airbus A330-302' where type_code='A333' and type_desc like'A330-302';
update aircraft set type_desc = 'Airbus A330-243' where type_code='A332' and type_desc like'A330-243';
update aircraft set type_desc = 'Airbus A330-743L' where type_code='A337' and type_desc like'A330-743L';
update aircraft set type_desc = 'Airbus A340-313' where type_code='A342' and type_desc like'A340-313';
update aircraft set type_desc = 'Airbus A380-841' where type_code='A388' and type_desc like'A380-841';
#
update aircraft set type_desc = 'Boeing 777-FS2' where type_code='B77L' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 777-328ER' where type_code='B77W' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 777-32W' where type_code='B77W' and type_desc like '777-32%';
update aircraft set type_desc = 'Boeing 777-381' where type_code='B77W' and type_desc like '777-38%';
update aircraft set type_desc = 'Boeing 737-200' where type_code='B733' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 737 Max 9' where type_code='B39M' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 737-4YO' where type_code='B734' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 737-900' where type_code='B739' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 737' where type_code='B737' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 747' where type_code='B744' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 747-8F' where type_code='B748' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 767' where type_code='B752' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 767-322' where type_code='B763' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 777-223' where type_code='B772' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 777-300' where type_code='B773' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 787-8' where type_code='B788' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 787 Dreamliner' where type_code='B789' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 787-10' where type_code='B78X' and type_desc='Boeing';
update aircraft set type_desc = 'Boeing 739' where type_code='B739' and type_desc='Boeing';
#
update aircraft set type_desc = 'Scheibe SF-25C Falke' where type_code='SF25' and type_desc='Boeing';
#
update aircraft set type_desc = 'Beech 20' where type_code='BE20' and type_desc='Beech';
update aircraft set type_desc = 'Beech 33' where type_code='BE33' and type_desc='Beech';
update aircraft set type_desc = 'Cessna 172' where type_code='C172' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 180' where type_code='C180' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 182' where type_code='C182' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 525A' where type_code='C25A' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 525 Citation' where type_code='C525' and type_desc='525';
update aircraft set type_desc = 'Cessna 525B' where type_code='C25B' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 525M' where type_code='C25M' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna T303-J' where type_code='C30J' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 525' where type_code='C525' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 560XL' where type_code='C56X' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 650 Citation' where type_code='C650' and type_desc='Cessna';
update aircraft set type_desc = 'Cessna 650 Citation' where type_code='C650' and type_desc='650';
#
update aircraft set type_desc = 'Van''s RV7' where type_code='RV7' and type_desc='Van''s';
update aircraft set type_desc = 'Bell 429 GlobalRanger' where type_code='B429' and type_desc='429';
update aircraft set type_desc = 'Rockwell Commander 112' where type_code='AC11' and type_desc='112';
update aircraft set type_desc = 'Piper PA-28 Cherokee' where type_code='P28B' and type_desc='Piper';
update aircraft set type_desc = 'Pilatus PC-12' where type_code='PC12' and type_desc='Pilatus';

EOD
