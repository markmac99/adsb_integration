import os

from adsbDatabases import AircraftTypeDB

here = os.path.split(__file__)[0]
datadir = os.path.join(here,'../data')

print(f'using {datadir}')


def test_addAndDelType():
    db = AircraftTypeDB(datadir)
    db.addType('XXXX','YYYYYY')
    type_desc = db.getType('XXXX')
    assert type_desc == 'YYYYYY'

    db.delType('XXXX')
    type_desc = db.getType('XXXX')
    assert type_desc is None
    db.closeDatabase()


def test_getGoodType():
    db = AircraftTypeDB(datadir)
    type_code = 'DA42'
    type_desc = db.getType(type_code)
    assert type_desc == 'Diamond DA42 NG Twin Star'
    db.closeDatabase()


def test_getBadType():
    db = AircraftTypeDB(datadir)
    type_code = 'ZXZXZXZX'
    type_desc = db.getType(type_code)
    assert type_desc is None
    db.closeDatabase()

def test_getMangledType():
    db = AircraftTypeDB(datadir)
    type_code = '%_£$%'
    type_desc = db.getType(type_code)
    assert type_desc is None
    db.closeDatabase()

def test_addTypeByRegId():
    db = AircraftTypeDB(datadir)
    # lookup aircraft from Nepal as a test
    cod, desc = db.addTypeByRegId('9N-AMZ')
    assert cod == 'AT75'
    assert desc == 'ATR 72-500'
    db.closeDatabase()


