import os

from adsbDatabases import AircraftDB

here = os.path.split(__file__)[0]
datadir = os.path.join(here,'../data')

print(f'using {datadir}')


def test_getByHexId():
    db = AircraftDB(datadir)
    res = db.getAircraft(hex_ident='406014')
    assert res == ('406014','G-EZTJ','EZY62AZ','A20N','Airbus A320-271N')
    db.closeDatabase()

def test_getByRegId():
    db = AircraftDB(datadir)
    res = db.getAircraft(reg_id = 'G-EZTJ')
    assert res == ('406014','G-EZTJ','EZY62AZ','A20N','Airbus A320-271N')
    db.closeDatabase()

def test_getByCallSign():
    db = AircraftDB(datadir)
    res = db.getAircraft(call_sign='EZY62AZ')
    assert res == ('406014','G-EZTJ','EZY62AZ','A20N','Airbus A320-271N')
    db.closeDatabase()

def test_getByBadHexId():
    db = AircraftDB(datadir)
    res = db.getAircraft(hex_ident='FFFFFF')
    assert res == ('FFFFFF','','','','')
    db.closeDatabase()


def test_fixupCallsign():
    db = AircraftDB(datadir)
    res = db.fixupCallSign('','G-FIFI')
    assert res == 'GFIFI'

    db = AircraftDB(datadir)
    res = db.fixupCallSign('-','G-FIFI')
    assert res == 'GFIFI'

def test_fixupCallsignWasGood():
    db = AircraftDB(datadir)
    res = db.fixupCallSign('ABC123','G-FIFI')
    assert res == 'ABC123'
