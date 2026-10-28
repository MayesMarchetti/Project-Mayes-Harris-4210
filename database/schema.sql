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
