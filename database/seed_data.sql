-- Starting rows. Load database/schema.sql first.
--
-- The cities insert is safe to run more than once (ON DUPLICATE KEY UPDATE).
-- The examples insert is not: clear that table first if you re-run this file.
-- The `areas` and `area_activities` tables are not seeded here;
-- pipeline/build_db.py fills them. The activities insert is safe to re-run.

-- The kit's rows for the examples table. Remove them with the table.
INSERT INTO examples (name, description) VALUES
    ('First example', 'Every row on the Examples page came from this table.'),
    ('Second example', 'Edit or delete these once you can see them working.'),
    ('Third example', 'Then replace the whole table with one of your own.');

-- Major Georgia cities. Coordinates are written longitude-first and loaded
-- with 'axis-order=long-lat' so MySQL stores them correctly (see schema.sql).
-- Add more the same way; they show up in the dropdown automatically.
INSERT INTO cities (name, county, location) VALUES
    ('Albany',        'Dougherty',  ST_GeomFromText('POINT(-84.1557 31.5785)', 4326, 'axis-order=long-lat')),
    ('Americus',      'Sumter',     ST_GeomFromText('POINT(-84.2327 32.0724)', 4326, 'axis-order=long-lat')),
    ('Athens',        'Clarke',     ST_GeomFromText('POINT(-83.3576 33.9519)', 4326, 'axis-order=long-lat')),
    ('Atlanta',       'Fulton',     ST_GeomFromText('POINT(-84.3880 33.7490)', 4326, 'axis-order=long-lat')),
    ('Augusta',       'Richmond',   ST_GeomFromText('POINT(-82.0105 33.4735)', 4326, 'axis-order=long-lat')),
    ('Blue Ridge',    'Fannin',     ST_GeomFromText('POINT(-84.3241 34.8640)', 4326, 'axis-order=long-lat')),
    ('Brunswick',     'Glynn',      ST_GeomFromText('POINT(-81.4915 31.1499)', 4326, 'axis-order=long-lat')),
    ('Carrollton',    'Carroll',    ST_GeomFromText('POINT(-85.0766 33.5801)', 4326, 'axis-order=long-lat')),
    ('Cartersville',  'Bartow',     ST_GeomFromText('POINT(-84.7999 34.1651)', 4326, 'axis-order=long-lat')),
    ('Columbus',      'Muscogee',   ST_GeomFromText('POINT(-84.9877 32.4610)', 4326, 'axis-order=long-lat')),
    ('Dahlonega',     'Lumpkin',    ST_GeomFromText('POINT(-83.9849 34.5326)', 4326, 'axis-order=long-lat')),
    ('Dalton',        'Whitfield',  ST_GeomFromText('POINT(-84.9702 34.7698)', 4326, 'axis-order=long-lat')),
    ('Dublin',        'Laurens',    ST_GeomFromText('POINT(-82.9038 32.5404)', 4326, 'axis-order=long-lat')),
    ('Gainesville',   'Hall',       ST_GeomFromText('POINT(-83.8241 34.2979)', 4326, 'axis-order=long-lat')),
    ('LaGrange',      'Troup',      ST_GeomFromText('POINT(-85.0313 33.0393)', 4326, 'axis-order=long-lat')),
    ('Macon',         'Bibb',       ST_GeomFromText('POINT(-83.6324 32.8407)', 4326, 'axis-order=long-lat')),
    ('Marietta',      'Cobb',       ST_GeomFromText('POINT(-84.5499 33.9526)', 4326, 'axis-order=long-lat')),
    ('Milledgeville', 'Baldwin',    ST_GeomFromText('POINT(-83.2321 33.0801)', 4326, 'axis-order=long-lat')),
    ('Rome',          'Floyd',      ST_GeomFromText('POINT(-85.1647 34.2570)', 4326, 'axis-order=long-lat')),
    ('Savannah',      'Chatham',    ST_GeomFromText('POINT(-81.0912 32.0809)', 4326, 'axis-order=long-lat')),
    ('Statesboro',    'Bulloch',    ST_GeomFromText('POINT(-81.7832 32.4488)', 4326, 'axis-order=long-lat')),
    ('Thomasville',   'Thomas',     ST_GeomFromText('POINT(-83.9788 30.8366)', 4326, 'axis-order=long-lat')),
    ('Tifton',        'Tift',       ST_GeomFromText('POINT(-83.5085 31.4505)', 4326, 'axis-order=long-lat')),
    ('Toccoa',        'Stephens',   ST_GeomFromText('POINT(-83.3324 34.5773)', 4326, 'axis-order=long-lat')),
    ('Valdosta',      'Lowndes',    ST_GeomFromText('POINT(-83.2785 30.8327)', 4326, 'axis-order=long-lat')),
    ('Vidalia',       'Toombs',     ST_GeomFromText('POINT(-82.4135 32.2177)', 4326, 'axis-order=long-lat')),
    ('Warner Robins', 'Houston',    ST_GeomFromText('POINT(-83.6242 32.6130)', 4326, 'axis-order=long-lat')),
    ('Waycross',      'Ware',       ST_GeomFromText('POINT(-82.3540 31.2136)', 4326, 'axis-order=long-lat'))
AS new
ON DUPLICATE KEY UPDATE county = new.county, location = new.location;

-- The three activities. The pipeline and the map's toggles use the slugs.
INSERT INTO activities (slug, name) VALUES
    ('hunting', 'Hunting'),
    ('fishing', 'Fishing'),
    ('hiking',  'Hiking')
AS new
ON DUPLICATE KEY UPDATE name = new.name;
