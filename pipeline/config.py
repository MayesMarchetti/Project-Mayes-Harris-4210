"""
Pipeline configuration — file locations, source field names, and classification rules.

This is the file you'll edit most. Source datasets rename fields between
versions, so field names are given as lists of candidates: the first one that
exists in the file is used. If the pipeline stops with "Could not find the
... field", open the file in QGIS (or print gdf.columns) and add the real
column name to the matching list below.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DATA = ROOT / "raw_data"

# ---------------------------------------------------------------------------
# Georgia DNR ArcGIS REST endpoint (used by download_dnr.py)
# Paste the *layer* URL, e.g.
#   https://<server>/arcgis/rest/services/<folder>/GADNRLands2015/MapServer/0
# (a trailing /query is fine too).
# ---------------------------------------------------------------------------
DNR_REST_URL = "https://geospat.gatech.edu/arcgis/rest/services/Coast/GCAMP_Fisheries/MapServer/20"
DNR_WHERE = "1=1"          # optional server-side filter
DNR_PAGE_SIZE = 1000       # the service's maxRecordCount

# ---------------------------------------------------------------------------
# Raw input locations. A folder path means "use the first .gdb/.gpkg/.shp/
# .geojson found inside it".
# ---------------------------------------------------------------------------
PADUS_PATH = RAW_DATA / "padus"                      # PAD-US Georgia .gdb or .shp
PADUS_LAYER = None                                   # None = auto-pick the "Fee" layer in a .gdb
DNR_GEOJSON = RAW_DATA / "ga_dnr_lands.geojson"      # written by download_dnr.py
WMA_CSV = RAW_DATA / "ga_wmas.csv"                   # optional
COUNTIES_PATH = RAW_DATA / "counties"                # Census county boundaries

# Optional water layers for the "boundary touches a lake or river" fishing rule.
# Defaults target the USGS NHD Georgia state geodatabase. Missing files are skipped.
# 'where' is an SQL filter applied while reading (NHD FType codes:
# 390 = Lake/Pond, 436 = Reservoir, 460 = Stream/River). Field names can be
# "FType" or "ftype" depending on the NHD release.
WATER_SOURCES = [
    {"path": RAW_DATA / "water", "layer": "NHDWaterbody", "where": "FType IN (390, 436)", "min_acres": 5},
    {"path": RAW_DATA / "water", "layer": "NHDArea", "where": "FType = 460", "min_acres": 0},
]
WATER_TOUCH_DISTANCE_M = 30   # an area "touches" water if within this many meters

# ---------------------------------------------------------------------------
# Geometry processing
# ---------------------------------------------------------------------------
SIMPLIFY_TOLERANCE_DEG = 0.0005   # ~50 m. Larger = smaller/faster map, rougher edges.
MIN_ACRES = 5                     # drop slivers and tiny parcels below this size
COUNTY_MIN_SHARE = 0.02           # list a county only if >= 2% of the area falls in it
GEORGIA_BBOX = (-85.7, 30.3, -80.7, 35.1)  # minLng, minLat, maxLng, maxLat

# ---------------------------------------------------------------------------
# PAD-US field names (PAD-US 3.x / 4.x "Fee" layer). Adjust if your version differs.
# ---------------------------------------------------------------------------
PADUS_FIELDS = {
    "name": ["Unit_Nm"],
    "agency_code": ["Mang_Name"],                 # e.g. USFS, FWS, SDNR
    "agency_desc": ["d_Mang_Nam", "d_Mang_Name"], # e.g. "Forest Service"
    "manager_type": ["Mang_Type"],                # FED, STAT, LOC, NGO, ...
    "designation": ["d_Des_Tp", "Des_Tp"],        # e.g. "National Forest"
    "access": ["Pub_Access", "d_Pub_Acce"],
    "state": ["State_Nm"],
}
# PAD-US stores access as a code (OA/RA) and a description column; both are accepted.
PADUS_ACCESS_KEEP = {"OA", "RA", "Open Access", "Restricted Access"}

# Friendly agency names for PAD-US Mang_Name codes. Unlisted codes fall back
# to the d_Mang_Nam description.
PADUS_AGENCY_NAMES = {
    "USFS": "USDA Forest Service",
    "FWS": "U.S. Fish and Wildlife Service",
    "NPS": "National Park Service",
    "USACE": "U.S. Army Corps of Engineers",
    "BLM": "Bureau of Land Management",
    "DOD": "U.S. Department of Defense",
    "TVA": "Tennessee Valley Authority",
    "SDNR": "Georgia Department of Natural Resources",
    "SFW": "Georgia DNR Wildlife Resources Division",
    "SPR": "Georgia State Parks & Historic Sites",
    "CITY": "city government",
    "CNTY": "county government",
}

# Land type used when no name/designation rule matches, keyed by PAD-US Mang_Type.
MANAGER_TYPE_FALLBACK = {
    "FED": "Federal Land",
    "STAT": "State Conservation Land",
    "LOC": "Local Park",
    "NGO": "Conservation Land",
}

# ---------------------------------------------------------------------------
# Georgia DNR lands layer (GADNRLands2015) field names. These are guesses —
# check the layer's field list on its REST page and edit as needed.
# ---------------------------------------------------------------------------
DNR_FIELDS = {
    "name": ["PROP_NAME", "PROPNAME", "PROPERTY", "NAME", "Name", "SITE_NAME", "LABEL"],
    "type": ["PROP_TYPE", "PROPTYPE", "TYPE", "LANDTYPE", "LAND_TYPE", "CATEGORY", "USE_"],
    "division": ["DIVISION", "DIV", "MANAGER", "MANAGED_BY", "AGENCY"],
    "url": ["URL", "WEBSITE", "WEB", "LINK"],
}
DNR_DIVISION_NAMES = {
    "WRD": "Georgia DNR Wildlife Resources Division",
    "PRHSD": "Georgia State Parks & Historic Sites",
    "SPHS": "Georgia State Parks & Historic Sites",
    "HPD": "Georgia DNR Historic Preservation Division",
    "CRD": "Georgia DNR Coastal Resources Division",
}
DNR_DEFAULT_AGENCY = "Georgia Department of Natural Resources"

# ---------------------------------------------------------------------------
# Optional WMA CSV: logical name -> actual column header
# ---------------------------------------------------------------------------
WMA_CSV_COLUMNS = {"name": "name", "acres": "acres", "phone": "phone", "map_url": "map_url"}

# ---------------------------------------------------------------------------
# Land type rules: regex (matched against "name | designation | agency",
# lowercased) -> canonical land_type. First match wins, so order matters.
# ---------------------------------------------------------------------------
LAND_TYPE_RULES = [
    (r"public fishing area|\bpfa\b", "Public Fishing Area"),
    (r"wildlife management area|\bwma\b", "Wildlife Management Area"),
    (r"national wildlife refuge|\bnwr\b", "National Wildlife Refuge"),
    (r"national forest", "National Forest"),
    (r"national (park|recreation area|seashore|monument|battlefield|military park|"
     r"historical park|historic site|preserve)", "National Park Unit"),
    (r"state park", "State Park"),
    (r"historic site", "State Historic Site"),
    (r"natural area|heritage preserve|nature preserve", "Natural Area"),
    (r"corps of engineers|\busace\b", "Corps of Engineers Land"),
    (r"local park|city park|county park|local recreation", "Local Park"),
]
# Land types considered "not specific"; dedupe prefers a specific type when merging.
GENERIC_LAND_TYPES = {"Other Public Land", "Federal Land", "State Conservation Land", "Conservation Land"}

# ---------------------------------------------------------------------------
# Activity classification rules (classify.py). Every tag is marked "likely".
# ---------------------------------------------------------------------------
HUNTING_LAND_TYPES = {"Wildlife Management Area", "National Forest", "National Wildlife Refuge",
                      "Corps of Engineers Land"}
FISHING_LAND_TYPES = {"Public Fishing Area"}
HIKING_LAND_TYPES = {"State Park", "National Forest", "National Park Unit", "Natural Area"}
WATER_NAME_PATTERN = r"\b(lake|river|creek|reservoir|pond|lakes)\b"
TRAIL_NAME_PATTERN = r"\b(trail|greenway|trailhead)\b"
# Names (or parts of names) of known trail systems; matched case-insensitively.
KNOWN_TRAIL_SYSTEMS = [
    "Appalachian Trail", "Benton MacKaye", "Pinhoti", "Bartram", "Pine Mountain",
    "Silver Comet", "Arabia Mountain", "Chattahoochee River National Recreation Area",
]

# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------
SOURCE_PRIORITY = ["gadnr", "padus"]   # when merging, keep the record from the earlier source
DEDUPE_MIN_OVERLAP = 0.80              # shared area / larger area
# Words removed before comparing names, so "Pinelog WMA" == "Pinelog Wildlife Management Area".
NAME_STRIP_PATTERNS = [
    r"wildlife management area", r"\bwma\b", r"public fishing area", r"\bpfa\b",
    r"national wildlife refuge", r"\bnwr\b", r"state park", r"\bsp\b", r"\bthe\b",
]

# Fallback "official website" when the source has no URL for an area.
AGENCY_WEBSITES = {
    "Georgia DNR Wildlife Resources Division": "https://georgiawildlife.com/",
    "Georgia State Parks & Historic Sites": "https://gastateparks.org/",
    "Georgia Department of Natural Resources": "https://gadnr.org/",
    "USDA Forest Service": "https://www.fs.usda.gov/",
    "U.S. Fish and Wildlife Service": "https://www.fws.gov/",
    "National Park Service": "https://www.nps.gov/",
    "U.S. Army Corps of Engineers": "https://www.usace.army.mil/",
}

DB_BATCH_SIZE = 100   # rows per INSERT; lower it if MySQL reports "packet too large"
