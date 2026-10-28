# Georgia Outdoors

A map of public hunting, fishing, and hiking areas in Georgia. Area boundaries, activities, and descriptions are stored in MySQL and served to the map by a small Flask server.

- **Frontend:** plain HTML, CSS, and JavaScript, using [Leaflet](https://leafletjs.com/), Leaflet.markercluster, and OpenStreetMap tiles.
- **Backend:** Flask and SQLAlchemy, with MySQL 8 spatial columns.
- **Pipeline:** Python with geopandas and shapely. It imports PAD-US and Georgia DNR data, removes duplicates, tags activities, and writes descriptions.

## Requirements

- Python 3.10 or newer
- MySQL **8.0.19 or newer**. The project uses SRID columns, `JSON_OVERLAPS`, `LATERAL` joins, and the `INSERT … AS new` syntax.
- An internet connection for the map tiles and CDN scripts

```
pip install -r requirements.txt
```

## 1. Create the database

Run `schema.sql` in MySQL Workbench (File → Open SQL Script → Execute), or from the command line:

```
mysql -u root -p < schema.sql
```

This creates the `georgia_outdoors` database with the `areas` and `cities` tables, and fills in 28 Georgia cities. It's safe to run again.

Optionally, create a dedicated user for the app instead of using root:

```sql
CREATE USER 'georgia_outdoors'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON georgia_outdoors.* TO 'georgia_outdoors'@'localhost';
```

## 2. Set up `.env`

Copy `.env.example` to `.env` and fill in your MySQL details:

```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=georgia_outdoors
DB_PASSWORD=your-password
DB_NAME=georgia_outdoors
```

`.env` is listed in `.gitignore`. Never commit it.

## 3. Download the source data into `raw_data/`

```
raw_data/
  padus/                  PAD-US Georgia: a .gdb folder or a .shp file (required unless you use only DNR data)
  ga_dnr_lands.geojson    written by pipeline/download_dnr.py
  counties/               Census county boundaries (.shp, .geojson, or .gpkg)
  ga_wmas.csv             optional: name, acres, phone, map_url
  water/                  optional: USGS NHD Georgia state geodatabase (.gdb)
```

| File | Where to get it |
|---|---|
| **PAD-US** | USGS Protected Areas Database: https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-download. Download the Georgia state file. The pipeline uses the "Fee" layer automatically and keeps only rows where `Pub_Access` is Open or Restricted Access. |
| **GA DNR lands** | Paste the GADNRLands2015 layer URL into `DNR_REST_URL` in `pipeline/config.py`, then run `python pipeline/download_dnr.py`. It downloads the layer 1,000 records at a time. |
| **Counties** | U.S. Census cartographic boundary files: https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html. Download "Counties" (500k). The pipeline keeps only Georgia (`STATEFP = 13`). |
| **WMA CSV** (optional) | Any CSV with the columns `name, acres, phone, map_url`. Rows are matched to areas by name. If your column names differ, edit `WMA_CSV_COLUMNS` in `config.py`. |
| **Water** (optional) | USGS National Hydrography Dataset, Georgia state geodatabase: https://www.usgs.gov/national-hydrography/access-national-hydrography-products. It enables the "boundary touches a lake or river" fishing rule. Without it, that rule is skipped. |

> **Field names change between data versions.** All source field names are in `pipeline/config.py` (`PADUS_FIELDS`, `DNR_FIELDS`, and so on) as lists of candidate names. The DNR field names in particular are educated guesses, so check them against the layer's field list on its REST page. If a name isn't found, the pipeline stops and lists the columns the file actually has, so you can add the right one.

## 4. Run the pipeline

```
python pipeline/build_db.py
```

It runs four steps and loads the results into MySQL:

1. **import.py**: reads each source, reprojects it to WGS84, fixes invalid geometry, converts polygons to MultiPolygons, simplifies them (`SIMPLIFY_TOLERANCE_DEG`, 0.0005° by default), and computes the centroid, acreage, and counties.
2. **dedupe.py**: merges PAD-US and DNR records that describe the same place, either because their names match or because they overlap by at least 80%. The DNR record is kept and both sources are listed in `sources`. This step also merges in the WMA CSV.
3. **classify.py**: tags hunting, fishing, and hiking using the rules in `config.py`. Every tag is marked `"likely"`, and `activity_rules` records which rule produced it.
4. **describe.py**: writes a 2–3 sentence description using only database fields: name, type, agency, county, acreage, activities, and the nearest city's distance and direction (from `ST_Distance_Sphere`).

It ends with a summary of rows inserted, updated, skipped, and failed. You can re-run it at any time: rows are matched on `source_key`, so they're updated instead of duplicated. Areas that drop out of the source data are **not** deleted automatically.

Each step can also run on its own while you're checking things, for example `python pipeline/import.py` or `python pipeline/classify.py`. Run `python pipeline/describe.py` by itself to regenerate descriptions after you edit the templates.

## 5. Start the site

```
python server.py
```

Open **http://localhost:8000**. Set `PORT` in `.env` to use a different port. Only `index.html`, `css/`, `js/`, and the state outline are served, so `.env` and `raw_data/` are never exposed.

### API

| Endpoint | Returns |
|---|---|
| `GET /api/cities` | Cities for the dropdown |
| `GET /api/areas?city=<id>&radius=<miles>&activities=hunting,fishing` | Matching areas with their centroid and summary fields (no boundary) |
| `GET /api/areas/<id>` | The full record, including the boundary GeoJSON and description |
| `GET /api/areas/geojson?bbox=minLng,minLat,maxLng,maxLat&activities=…` | Boundary polygons in the map view, found with `MBRIntersects` |

Boundaries load only at zoom level 9 or closer (`MIN_POLYGON_ZOOM` in `js/map.js`) and are capped at 1,500 per request (`MAX_POLYGONS` in `server.py`).

## Editing a description by hand

Set `description_source = 'manual'` so the pipeline never overwrites your text:

```sql
UPDATE areas
SET description = 'Pinelog WMA covers rolling hills in Bartow and Cherokee counties. Check DNR''s website for current seasons and regulations.',
    description_source = 'manual'
WHERE name = 'Pinelog WMA';
```

(Inside SQL strings, write an apostrophe as two single quotes: `''`.)

To go back to the generated text:

```sql
UPDATE areas SET description_source = 'template' WHERE name = 'Pinelog WMA';
```

Then run `python pipeline/describe.py`.

## A note on coordinates (axis order)

MySQL follows the official definition of SRID 4326, which puts **latitude first**. GeoJSON and Leaflet put **longitude first**. This project never hand-builds WKT for SRID 4326 columns:

- Data goes in with `ST_GeomFromGeoJSON(...)`, or with `ST_GeomFromText(..., 4326, 'axis-order=long-lat')` for the city seed data.
- Data comes out with `ST_AsGeoJSON(...)`, `ST_Latitude()`, and `ST_Longitude()`.

If you write your own spatial SQL, follow the same rules.

## Project structure

```
index.html, css/, js/          Frontend (js/app.js holds all API calls)
server.py                      Flask static server + JSON API
schema.sql                     Database, tables, city seed data
.env.example                   Template for DB credentials
pipeline/config.py             Paths, field names, rules: edit this first
pipeline/download_dnr.py       ArcGIS REST downloader for the DNR layer
pipeline/import.py             Step 1
pipeline/dedupe.py             Step 2
pipeline/classify.py           Step 3
pipeline/describe.py           Step 4
pipeline/build_db.py           Runs everything and loads MySQL
pipeline/common.py, db.py      Shared helpers / DB connection
data/georgia-boundary.geojson  State outline
data/areas.json                Old placeholder data (no longer used)
```

## Disclaimer

Boundaries and activities are approximate. Always check the managing agency's regulations before you go.
