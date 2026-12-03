-- Starting rows. Load database/schema.sql first.
--
-- The whole file is safe to run more than once (ON DUPLICATE KEY UPDATE).
-- The `areas` and `area_activities` tables are not seeded here;
-- pipeline/build_db.py fills them. The activities insert is safe to re-run.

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

-- A demo member, so the member pages look in use. Saved areas, trips and pins
-- are private, so they only show to the member who owns them: README gives
-- this account's email and password as a PUBLIC demo login. It is not a
-- secret, and the password is stored hashed (werkzeug), like any account.
--
-- The rows below find areas by source_key, which the pipeline keeps stable,
-- and the demo member by email. If the areas are not loaded yet they insert
-- nothing, so run this file again after pipeline/build_db.py.
INSERT INTO users (email, password_hash, home_city_id)
SELECT * FROM (
SELECT 'demo@georgia-outdoors.example' AS email,
       'scrypt:32768:8:1$lUzg2EXZtmOig09q$077efb5863d4b8973cb4cade3b0840146ff12f413461d1ac870daa7acc7f8d299dbf3a510c3707868a56869e10f7fbc3a5343ac1d06ff325d58d829a17b2bc47' AS password_hash,
       id AS home_city_id
FROM cities WHERE name = 'Milledgeville'
) AS new
ON DUPLICATE KEY UPDATE password_hash = new.password_hash, home_city_id = new.home_city_id;

-- The demo member's saved areas, with notes (C7).
INSERT INTO saved_areas (user_id, area_id, note)
SELECT * FROM (
SELECT u.id AS user_id, a.id AS area_id, s.note
FROM users u
JOIN (
    SELECT 'padus:cedar-creek-wildlife-management-area-sdnr-state-conservation-area:2145459a3c' AS source_key,
           'Deer opener spot. Park at the gate off Hwy 212, walk the creek road.' AS note
    UNION ALL SELECT 'padus:lake-sinclair-boat-ramp-sdnr-state-recreation-area:aea4bef9ec',
           'Bass are on the points early. Check the Oconee flow before going.'
    UNION ALL SELECT 'padus:bartram-forest-wildlife-management-area-sdnr-state-conservation-area:c7673bb573',
           'Closest WMA to town. Good short hike when there''s no time for Cedar Creek.'
    UNION ALL SELECT 'padus:oconee-greenway-park-unkl-local-park:5579c8699a',
           'After-work walk along the river.'
) AS s
JOIN areas a ON a.source_key = s.source_key
WHERE u.email = 'demo@georgia-outdoors.example'
) AS new
ON DUPLICATE KEY UPDATE note = new.note;

-- The demo member's trip log (N2). trips has no natural key, so a trip is
-- only added if the same member has no trip to that area on that day.
INSERT INTO trips (user_id, area_id, activity_id, trip_date, note)
SELECT u.id, a.id, ac.id, t.trip_date, t.note
FROM users u
JOIN (
    SELECT 'padus:lake-sinclair-boat-ramp-sdnr-state-recreation-area:aea4bef9ec' AS source_key,
           'fishing' AS slug, DATE '2026-10-25' AS trip_date,
           '6 largemouth on a shaky head, all off the rocky points.' AS note
    UNION ALL SELECT 'padus:bartram-forest-wildlife-management-area-sdnr-state-conservation-area:c7673bb573',
           'hiking', DATE '2026-11-08', 'About 4 miles on the main loop. Trail was dry.'
    UNION ALL SELECT 'padus:cedar-creek-wildlife-management-area-sdnr-state-conservation-area:2145459a3c',
           'fishing', DATE '2026-11-14', 'Slow day. Two crappie from the creek mouth.'
    UNION ALL SELECT 'padus:cedar-creek-wildlife-management-area-sdnr-state-conservation-area:2145459a3c',
           'hunting', DATE '2026-11-21', 'Saw four does from the ridge stand, no buck.'
    UNION ALL SELECT 'padus:oconee-greenway-park-unkl-local-park:5579c8699a',
           'hiking', DATE '2026-11-28', 'River was up and muddy after the rain.'
) AS t
JOIN areas a ON a.source_key = t.source_key
JOIN activities ac ON ac.slug = t.slug
WHERE u.email = 'demo@georgia-outdoors.example'
  AND NOT EXISTS (SELECT 1 FROM trips x
                  WHERE x.user_id = u.id AND x.area_id = a.id AND x.trip_date = t.trip_date);

-- The demo member's pins (N8). In as GeoJSON, longitude first (schema.sql's
-- axis-order rules). A pin is only added if the member has none with the same
-- description.
INSERT INTO pins (user_id, location, description)
SELECT u.id, ST_GeomFromGeoJSON(p.point), p.description
FROM users u
JOIN (
    SELECT '{"type": "Point", "coordinates": [-83.2040, 33.1395]}' AS point,
           '4 bass at the bend below the dam' AS description
    UNION ALL SELECT '{"type": "Point", "coordinates": [-83.5005, 33.2150]}',
           'Ridge stand: deer cross here at first light'
    UNION ALL SELECT '{"type": "Point", "coordinates": [-83.2905, 33.1702]}',
           'Brush pile, 12 ft deep. Crappie in November'
) AS p
WHERE u.email = 'demo@georgia-outdoors.example'
  AND NOT EXISTS (SELECT 1 FROM pins x WHERE x.user_id = u.id AND x.description = p.description);
