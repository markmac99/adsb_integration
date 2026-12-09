# some thoughts on using pyflightdata

from pyflightdata import FlightData

api=FlightData()    # Skip API credentials

alist = api.get_airport_arrivals(airport);    # Return: a JSON dictionary of xxxxx 

alist = api.get_info_by_tail_number('TC-MCP')
alist = api.get_history_by_tail_number('TC-MCP')

alist[0]['airport']['origin']['name']
alist[0]['airport']['origin']['code']['iata']
alist[0]['airport']['destination']['name']
alist[0]['airport']['destination']['code']['iata']
alist[0]['identification']['callsign']

so process is

- check flights db for callsign, return data if available
 if not 
	- call get_history_by_tail_number with the reg_id
	- extract callsign, origin and destination airport name
	- save callsign origin and dest in flights db


as a given aircraft may have future dates planned
 need to walk the list backwards to find the flight thats in progress 
this is indicated by 
fligh['status']['live'] == true

#pass airline-code from get_airlines to see all current live flights
	api.get_flights('AI1')

This matches callsign to route code
	[{'detail': {'callsign': 'AIC010', 'flight': 'AI10', 'operator': 'AIC'},

and i could then call 
	api.get_history_by_flight_number('AI101')
to get  origin and destination
	'airport': {'destination': {'code': {'iata': 'JFK', 'icao': 'KJFK'},

