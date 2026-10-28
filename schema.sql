-- ==========================================================================
-- Georgia Outdoors — MySQL schema
-- Requires MySQL 8.0.19 or newer (spatial SRIDs, JSON_OVERLAPS, LATERAL joins,
-- and the INSERT ... AS alias syntax used by the pipeline).
--
-- Run it with either:
--   mysql -u root -p < schema.sql
--   or open it in MySQL Workbench and execute the whole script.
--
-- Safe to re-run: everything uses IF NOT EXISTS / ON DUPLICATE KEY UPDATE.
-- If you change the database name here, change DB_NAME in .env to match.
-- ==========================================================================

CREATE DATABASE IF NOT EXISTS georgia_outdoors
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;

USE georgia_outdoors;

-- --------------------------------------------------------------------------
-- AXIS ORDER — READ THIS BEFORE WRITING SPATIAL SQL
--
-- SRID 4326 (WGS 84) officially defines its axes as LATITUDE first, then
-- LONGITUDE, and MySQL 8 follows that definition. GeoJSON (and Leaflet's
-- GeoJSON layer) always use LONGITUDE first, then LATITUDE.
--
-- So a hand-written 'POINT(-84.39 33.75)' with SRID 4326 would be read as
-- latitude -84.39, which is out of range (or silently wrong elsewhere).
--
-- Rules used throughout this project:
--   * Data goes in with ST_GeomFromGeoJSON(...) or with an explicit
--     'axis-order=long-lat' option. Both convert from lng/lat correctly.
--   * Data comes out with ST_AsGeoJSON(...), ST_Latitude(), or ST_Longitude(),
--     never ST_X()/ST_Y(), whose meaning depends on the axis order.
-- --------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS areas (
  id                   INT AUTO_INCREMENT PRIMARY KEY,
  -- Stable ID derived from the source data (e.g. "padus:...", "gadnr:...").
  -- Re-imports match on this to update rows instead of duplicating them.
  source_key           VARCHAR(255) NOT NULL,
  name                 VARCHAR(255) NOT NULL,
  land_type            VARCHAR(100),
  agency               VARCHAR(255),
  county               VARCHAR(255),          -- comma-separated when an area spans counties
  acres                DECIMAL(12,2),
  centroid             POINT NOT NULL SRID 4326,         -- always inside the boundary
  boundary             MULTIPOLYGON NOT NULL SRID 4326,  -- simplified for the web map
  activities           JSON,                   -- e.g. ["hunting", "fishing"]
  activity_confidence  VARCHAR(20),            -- "likely" for rule-based tags
  activity_rules       JSON,                   -- which rule tagged each activity
  description          TEXT,
  description_source   ENUM('template','manual') NOT NULL DEFAULT 'template',
  url                  VARCHAR(500),
  phone                VARCHAR(50),
  sources              JSON,                   -- every source record merged into this row
  last_updated         TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

  UNIQUE KEY uq_areas_source_key (source_key),
  SPATIAL INDEX sx_areas_centroid (centroid),
  SPATIAL INDEX sx_areas_boundary (boundary),
  INDEX ix_areas_land_type (land_type)
) ENGINE = InnoDB;

CREATE TABLE IF NOT EXISTS cities (
  id        INT AUTO_INCREMENT PRIMARY KEY,
  name      VARCHAR(100) NOT NULL,
  county    VARCHAR(100),
  location  POINT NOT NULL SRID 4326,

  UNIQUE KEY uq_cities_name (name),
  SPATIAL INDEX sx_cities_location (location)
) ENGINE = InnoDB;

-- --------------------------------------------------------------------------
-- City seed data. Coordinates are written longitude-first and loaded with
-- 'axis-order=long-lat' so MySQL stores them correctly (see note above).
-- Add more cities the same way; they appear in the dropdown automatically
-- and are used for "X miles northwest of <city>" in descriptions.
-- --------------------------------------------------------------------------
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
