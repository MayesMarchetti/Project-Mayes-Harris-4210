-- The tables this project needs. database/schema.md explains every one of them,
-- and changes in the same commit as this file.
--
-- Load this file first, then database/seed_data.sql. Safe to re-run: every
-- table uses IF NOT EXISTS. Needs MySQL 8.0.19 or newer (SRID columns,
-- JSON_OVERLAPS, and the INSERT ... AS alias used by the seed file and pipeline).
--
-- The `examples` table is the kit's, so the skeleton deploys and the Examples
-- page works on day one. Remove it (with blueprints/examples.py,
-- templates/examples.html, the two examples_bp lines in app.py and the
-- Examples link in base.html) once your first real table works.

CREATE TABLE IF NOT EXISTS examples (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- --------------------------------------------------------------------------
-- AXIS ORDER: read this before writing spatial SQL.
--
-- SRID 4326 (WGS 84) officially puts LATITUDE first, and MySQL 8 follows that.
-- GeoJSON and Leaflet put LONGITUDE first. So a hand-written
-- 'POINT(-84.39 33.75)' with SRID 4326 would be read as latitude -84.39.
--
-- Rules used throughout this project:
--   * In:  ST_GeomFromGeoJSON(...), or ST_GeomFromText(..., 4326, 'axis-order=long-lat').
--   * Out: ST_AsGeoJSON(...), ST_Latitude(), ST_Longitude(). Never ST_X()/ST_Y().
-- --------------------------------------------------------------------------

-- One row per public hunting, fishing, or hiking area. Filled by
-- pipeline/build_db.py from PAD-US and Georgia DNR data.
CREATE TABLE IF NOT EXISTS areas (
    id                   INT AUTO_INCREMENT PRIMARY KEY,
    -- Stable ID from the source data (e.g. "padus:...", "gadnr:..."). Re-imports
    -- match on this to update rows instead of duplicating them.
    source_key           VARCHAR(255) NOT NULL,
    name                 VARCHAR(255) NOT NULL,
    land_type            VARCHAR(100),
    agency               VARCHAR(255),
    county               VARCHAR(255),            -- comma-separated when an area spans counties
    acres                DECIMAL(12,2),
    centroid             POINT NOT NULL SRID 4326,          -- always inside the boundary
    boundary             MULTIPOLYGON NOT NULL SRID 4326,   -- simplified for the web map
    -- activities JSON is the map's current source of truth. It is being replaced
    -- by the area_activities junction table below (Core C1); it is dropped once
    -- blueprints/areas.py and the pipeline read and write area_activities.
    activities           JSON,                    -- e.g. ["hunting", "fishing"]
    activity_confidence  VARCHAR(20),             -- "likely" for rule-based tags
    activity_rules       JSON,                    -- which rule tagged each activity
    description          TEXT,
    -- 'manual' means a person wrote the description; the pipeline never overwrites it.
    description_source   ENUM('template','manual') NOT NULL DEFAULT 'template',
    url                  VARCHAR(500),
    phone                VARCHAR(50),
    sources              JSON,                    -- every source record merged into this row
    last_updated         TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    UNIQUE KEY uq_areas_source_key (source_key),
    SPATIAL INDEX sx_areas_centroid (centroid),
    SPATIAL INDEX sx_areas_boundary (boundary),
    INDEX ix_areas_land_type (land_type)
);

-- One row per major Georgia city: the map's city dropdown, and the
-- "about 45 miles northwest of Atlanta" part of each description.
CREATE TABLE IF NOT EXISTS cities (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    name      VARCHAR(100) NOT NULL,
    county    VARCHAR(100),
    location  POINT NOT NULL SRID 4326,

    UNIQUE KEY uq_cities_name (name),
    SPATIAL INDEX sx_cities_location (location)
);

-- ==========================================================================
-- Phase 1 design. Tables below are added in Module 7. Each FK says what
-- happens to the child row when its parent is deleted; schema.md says why.
-- ==========================================================================

-- The three things a person can do on public land. A lookup table, so an
-- activity is spelled one way everywhere, and the map's toggles come from here.
CREATE TABLE IF NOT EXISTS activities (
    id    TINYINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    slug  VARCHAR(20) NOT NULL,          -- 'hunting', 'fishing', 'hiking' (used in URLs)
    name  VARCHAR(50) NOT NULL,          -- 'Hunting' (shown on the page)

    UNIQUE KEY uq_activities_slug (slug)
);

-- JUNCTION: which activities each area allows. An area allows several
-- activities and an activity is allowed on hundreds of areas.
CREATE TABLE IF NOT EXISTS area_activities (
    area_id      INT NOT NULL,
    activity_id  TINYINT UNSIGNED NOT NULL,
    rule         VARCHAR(100) NOT NULL,                 -- which pipeline rule tagged it, e.g. 'land_type:Wildlife Management Area'
    confidence   ENUM('likely','confirmed') NOT NULL DEFAULT 'likely',

    -- An area is tagged with an activity once, however many rules matched.
    PRIMARY KEY (area_id, activity_id),
    INDEX ix_area_activities_activity (activity_id),
    CONSTRAINT fk_area_activities_area FOREIGN KEY (area_id)
        REFERENCES areas (id) ON DELETE CASCADE,
    CONSTRAINT fk_area_activities_activity FOREIGN KEY (activity_id)
        REFERENCES activities (id) ON DELETE RESTRICT
);

-- One person who can sign in (Core C4).
CREATE TABLE IF NOT EXISTS users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    email          VARCHAR(255) NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,      -- werkzeug generate_password_hash; never the password
    home_city_id   INT NULL,                   -- the city the map opens on for this member
    created_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- One account per email address.
    UNIQUE KEY uq_users_email (email),
    CONSTRAINT fk_users_home_city FOREIGN KEY (home_city_id)
        REFERENCES cities (id) ON DELETE SET NULL
);

-- JUNCTION: a member's saved areas, with their own note (Core C7). A member
-- saves many areas, and an area is saved by many members.
CREATE TABLE IF NOT EXISTS saved_areas (
    user_id   INT NOT NULL,
    area_id   INT NOT NULL,
    note      VARCHAR(500) NOT NULL DEFAULT '',
    saved_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- A member cannot save the same area twice.
    PRIMARY KEY (user_id, area_id),
    INDEX ix_saved_areas_area (area_id),
    CONSTRAINT fk_saved_areas_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_saved_areas_area FOREIGN KEY (area_id)
        REFERENCES areas (id) ON DELETE CASCADE
);

-- A member's trip log (Nice-to-have N2): one row per trip a member records
-- against an area - the day they went, the one activity, and their notes.
-- Not a junction like saved_areas: one member can log many trips to the same
-- area, so each trip has its own id.
CREATE TABLE IF NOT EXISTS trips (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    user_id      INT NOT NULL,
    area_id      INT NOT NULL,
    activity_id  TINYINT UNSIGNED NOT NULL,     -- hunting, fishing or hiking; same type as activities.id
    trip_date    DATE NOT NULL,                 -- the day of the trip, not when it was typed
    note         VARCHAR(1000) NOT NULL DEFAULT '',
    created_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- One member's history for one area, newest first, comes straight off this index.
    INDEX ix_trips_user_area_date (user_id, area_id, trip_date),
    INDEX ix_trips_area (area_id),
    CONSTRAINT fk_trips_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_trips_area FOREIGN KEY (area_id)
        REFERENCES areas (id) ON DELETE CASCADE,
    CONSTRAINT fk_trips_activity FOREIGN KEY (activity_id)
        REFERENCES activities (id) ON DELETE RESTRICT
);

-- API CACHE (weather.gov): the latest forecast for each area's centroid
-- (Core C5). Reused for 1 hour, then fetched again.
CREATE TABLE IF NOT EXISTS weather_forecasts (
    area_id        INT NOT NULL PRIMARY KEY,   -- one forecast per area
    grid_id        VARCHAR(10) NOT NULL,       -- e.g. 'FFC', from /points
    grid_x         SMALLINT UNSIGNED NOT NULL,
    grid_y         SMALLINT UNSIGNED NOT NULL,
    periods        JSON NOT NULL,              -- the forecast periods as weather.gov sent them
    nws_updated_at DATETIME NULL,              -- weather.gov's own updateTime
    fetched_at     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_weather_forecasts_area FOREIGN KEY (area_id)
        REFERENCES areas (id) ON DELETE CASCADE
);

-- API CACHE (USGS): stream gauges, found near an area once and kept (Core C6).
-- The nearest gauge to an area is a spatial query on `location`, not a
-- stored link, so a newly cached gauge is considered for every area.
CREATE TABLE IF NOT EXISTS river_gauges (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    usgs_id     VARCHAR(30) NOT NULL,             -- e.g. 'USGS-02223000'
    name        VARCHAR(255) NOT NULL,            -- 'OCONEE RIVER AT MILLEDGEVILLE, GA'
    location    POINT NOT NULL SRID 4326,
    fetched_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE KEY uq_river_gauges_usgs_id (usgs_id),
    SPATIAL INDEX sx_river_gauges_location (location)
);

-- API CACHE (USGS): one reading per gauge per hour, for the current value and
-- the 7-day chart. Rows older than 8 days are deleted when a gauge is refreshed.
CREATE TABLE IF NOT EXISTS river_readings (
    id            BIGINT AUTO_INCREMENT PRIMARY KEY,
    gauge_id      INT NOT NULL,
    reading_time  DATETIME NOT NULL,               -- UTC, as USGS reports it
    flow_cfs      DECIMAL(12,2) NULL,              -- parameter 00060
    gage_ft       DECIMAL(7,2) NULL,               -- parameter 00065
    fetched_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- A gauge has one reading per time, so a re-fetch updates, not duplicates.
    UNIQUE KEY uq_river_readings_gauge_time (gauge_id, reading_time),
    -- No CHECK on flow_cfs >= 0: Georgia's tidal gauges (lower Savannah,
    -- Altamaha) report negative flow when the tide runs upstream.
    CONSTRAINT fk_river_readings_gauge FOREIGN KEY (gauge_id)
        REFERENCES river_gauges (id) ON DELETE CASCADE
);
