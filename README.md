# readme for adsb_integration

Copyright Mark McIntyre, 2026

Various scripts to collect ADSB data from my ADSB receiver, contribute it to ADSBHub (and other destinations), and to collect global ADSB data from ADSBhub and store it locally.

## Initial Setup and Data Contribution

I'm using an off-the-shelf ADR Dongle with an ADSB vertical bottle antenna bought from eBay and connected to a Raspberry Pi3.

I installed `dump1090-fa` to capture ADSB data from the dongle.

I then installed [piAware](https://www.flightaware.com/adsb/piaware/install) so i could feed data to FlightAware and followed [these instructions](https://www.flightradar24.com/share-your-data) to feed to FlightRadar24. Piaware and FR24's feed both run as systemd services and so once configured will automatically send new data whenever its received.

Because i wanted access to global ADSB data as well as my local receiver's data, i set up contributions to [ADSBHub](https://www.adsbhub.org/howtofeed.php). This site provides access to global realtime ADSB data, provided you contribute to them.

ADSBhub's tool is a simple bash script intended to be run from cron, but to make things a little more robust I wrote a SystemD service to run the feed. The service file to run this feed is in the `send` folder.

## Collecting Local Data

I also wanted to access my ADSB data locally. The script `localAdsbData.py` does this by reading data from the local source and dumping it into a SQLite3 database called `localadsb.db`. This script can be run on-demand and will both dump data into the SQLite3 database, and print it onscreen.

The local source location and database directory are specified in an ini file thats shared with other tools.

## Collecting Remote Data

As noted above, because i'm contributing to ADSBHub I am able to collect data from it too. You can do this by reading from port 5002 on their server and translating the SBS messages that are received (provided you have a key of course).

Code to achieve this is in the `collect` folder, where I have leveraged code originally written by [aagnone3](https://github.com/aagnone3/adsb-parsing.git) to dump data into SQLite3.

This is more complex than it might sound, because ADSB messages are neither continuous nor guaranteed complete. Aircraft sometimes broadcast incomplete data (for example if there's been no change in altitude, heading etc but also simply because they choose not to broadcast everything), so and data may have to be cached awaiting more information on a given flight. Additionally, aircraft broadcast less frequently in unpopulated areas such as over ocean or while in steady flight and so data may be several minutes old.

Once a full row of data has been captured, its saved in a local database `sbsmessages.db`.

Note that only the most recent days worth of data are kept. This is because there are literally millions of ADSB messages per day, and so the database very rapidly becomes enormous. I found that i was receiving 6-10 million messages per day, and the database grew to about 1GB within three days. To keep data sizes sensible, a script `dailyCleardown.sh` should be run at about 1am each day.

The adsbCapture process runs as a systemd service because data are streamed continuously. However, the feed occasionally stalls and so there's a helper `checkFeed.sh` that monitors the feed and restarts it if no data has been received recently. This script also runs a few regular maintenance processes such as updating any missing or bad aircraft mappings.

Finally, there's a python script `remoteAdsbData.py` that can be used to retrieve the most recent data from the database and print it onscreen.

## Data Augmentation

ADSB messages generally contain only SOME of the data you might want. So, it has to be augmented from other sources.

At a minimum they will have an aircraft's hex-ident. This a hexadecimal code issued by the ICAO. Note that it is *not* its tailcode.

Other fields in a message include but are not limited to

- hex_ident aka ICAO code eg 40823C
- tail code eg C-FARA, N47453
- flight callsign eg BAW152, UAE39
- date/time the messsage was logged - note, two separate TEXT fields eg "2026/12/21","17:55:12"
- date/time the messsage was generated
- latitude/longitude in degrees
- ground speed in knots
- direction of travel in degrees
- altitude and rate of change of altitude in feet / feet per minute
- time, in seconds, since the aircraft last transmitted

Some, all, or none of these may be present. Here's two typical local ADSB messages:

``` json
{"hex":"4ca849","alt_baro":36000,"squawk":"7522","mlat":[],"tisb":[],"messages":15,"seen":9.3,"rssi":-24.1},
{"hex":"4d227e","flight":"RYR24MW ","alt_baro":30600,"alt_geom":31475,"gs":471.7,"ias":244,"tas":394,"mach":0.660,"track":157.6,"track_rate":0.00,"roll":-0.2,"mag_heading":160.1,"baro_rate":1152,"geom_rate":1216,"squawk":"2230","emergency":"none","category":"A3","nav_qnh":1013.6,"nav_altitude_mcp":31008,"nav_altitude_fms":37008,"nav_heading":161.7,"lat":52.059357,"lon":-1.534958,"nic":7,"rc":371,"seen_pos":1.3,"version":2,"nic_baro":1,"nac_p":8,"nac_v":1,"sil":3,"sil_type":"perhour","gva":1,"sda":2,"mlat":[],"tisb":[],"messages":1933,"seen":0.4,"rssi":-13.7},
```

As you can see the first message only tells us that 9.3 seconds ago, aircraft 4CA849 is travelling at 36,000 feet. On the other hand the second tells us that aircraft 4D227E is flying route RYR24MW, and is going at 471.7 knots, bearing 157.6 altitude 30600 feet.

Notably absent are the aircraft type and the flight route details. These have to be obtained by looking up the hex-ident and/or call-sign using other internet sources. I'm using three sources: FlightRadar24's free data to get origin and destination airports from callsigns, `blackswan.ch` for hex-ident lookups to get aircraft tail codes and type codes, and `aviationfanatic.net` to get human-readable names for aircraft.

The code for this is in `adsbDatabases.py`, and to avoid unnecessary lookups i store route,  aicraft and aircraft type data locally in SQLite3 databases. This works because a callsign such as RYR24MW almost always refers to the same route, while the mapping between hex-ident and aircraft type is constant, so if i see the same hex-ident again, i know the aircraft type and usually, but not always, its tail-code (tail-codes can change if an aircraft is re-registered).

Not even this is always sufficient however. Some private and military aircraft don't publish their details.... So i have a process that runs periodically to dump unknown aircraft details to a file `missingdata.csv`. I then manually fill in the blanks and send it back to my Pi, where its picked up by `checkFeed.sh` and integrated into the databases.

In principle you can obtain more data from FlightRadar24 or FlightAware via their APIs but these can be costly - for example a license for Flightware is free, but each message costs $0.05 after the first 1000, which adds up when you detect 700 aircraft per day. So don't try that!

## API

Lastly, i wanted to make the augmented data available on my local network, merging both the local and remote data to provide a fuller picture. This is handled via a simple Flask-based API in the `api` folder.
