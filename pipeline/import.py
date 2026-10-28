"""
Step 1 — Import raw sources into one clean GeoDataFrame.

Reads PAD-US and the Georgia DNR lands layer, then for every area:
  * reprojects to WGS84 (EPSG:4326)
  * fixes invalid geometry (make_valid) and converts it to a MultiPolygon
  * computes acreage and a centroid (in an equal-area projection)
  * simplifies the boundary for the web map
  * finds the county or counties it lies in

Run it alone to check your raw files:  python pipeline/import.py

Note: "import" is a Python keyword, so other scripts load this file with
importlib.import_module("import") instead of a normal import statement.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict

import geopandas as gpd
import pandas as pd
import pyogrio

import config
from common import (EQUAL_AREA_CRS, SQ_METERS_PER_ACRE, WGS84, clean, find_vector_source,
                    pick_field, to_multipolygon)

OUTPUT_COLUMNS = ["source_key", "source", "name", "land_type", "agency", "url", "phone",
                  "sources", "acres", "centroid", "geom_ea", "geometry"]


def make_key(prefix, *parts):
    """Stable source_key built from identifying fields (not row numbers, which change)."""
    text = "|".join((clean(p) or "").lower() for p in parts)
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}:{slug[:200]}:{digest}"


def infer_land_type(*texts, fallback="Other Public Land"):
    blob = " | ".join(t for t in (clean(x) for x in texts) if t).lower()
    for pattern, land_type in config.LAND_TYPE_RULES:
        if re.search(pattern, blob):
            return land_type
    return fallback


def empty_frame():
    return gpd.GeoDataFrame(columns=OUTPUT_COLUMNS, geometry="geometry", crs=WGS84)


# ---------------------------------------------------------------------------
# PAD-US
# ---------------------------------------------------------------------------
def read_padus(stats):
    src = find_vector_source(config.PADUS_PATH)
    if src is None:
        print(f"! PAD-US not found at {config.PADUS_PATH} — skipping.")
        return empty_frame()

    layer = config.PADUS_LAYER
    if layer is None and src.suffix.lower() in (".gdb", ".gpkg"):
        names = [str(name) for name, _ in pyogrio.list_layers(src)]
        fee_layers = [n for n in names if "fee" in n.lower()]
        layer = fee_layers[0] if fee_layers else names[0]
    print(f"Reading PAD-US: {src.name}" + (f" (layer {layer})" if layer else ""))
    raw = gpd.read_file(src, layer=layer) if layer else gpd.read_file(src)

    fields = config.PADUS_FIELDS
    cols = raw.columns
    name_col = pick_field(cols, fields["name"], "PAD-US name")
    access_col = pick_field(cols, fields["access"], "PAD-US public access")
    code_col = pick_field(cols, fields["agency_code"], "PAD-US agency code", required=False)
    desc_col = pick_field(cols, fields["agency_desc"], "PAD-US agency description", required=False)
    type_col = pick_field(cols, fields["manager_type"], "PAD-US manager type", required=False)
    des_col = pick_field(cols, fields["designation"], "PAD-US designation", required=False)
    state_col = pick_field(cols, fields["state"], "PAD-US state", required=False)

    if state_col:
        raw = raw[raw[state_col].isin(["GA", "Georgia"])]
    before = len(raw)
    raw = raw[raw[access_col].isin(config.PADUS_ACCESS_KEEP)]
    stats["padus_not_public"] += before - len(raw)

    def column(col):
        return raw[col].map(clean) if col else pd.Series(None, index=raw.index, dtype=object)

    df = gpd.GeoDataFrame({
        "name": column(name_col),
        "agency_code": column(code_col),
        "agency_desc": column(desc_col),
        "manager_type": column(type_col),
        "designation": column(des_col),
    }, geometry=raw.geometry.make_valid(), crs=raw.crs)

    missing = df["name"].isna()
    stats["no_name"] += int(missing.sum())
    df = df[~missing]

    # PAD-US splits one unit (e.g. a national forest) into many parcels. Merge
    # parcels that share name + manager + designation into one area.
    df = df.dissolve(by=["name", "agency_code", "designation"], as_index=False, dropna=False,
                     aggfunc="first")

    df["agency"] = [config.PADUS_AGENCY_NAMES.get(code) or desc or code
                    for code, desc in zip(df.agency_code, df.agency_desc)]
    df["land_type"] = [
        infer_land_type(n, d, a, fallback=config.MANAGER_TYPE_FALLBACK.get(mt, "Other Public Land"))
        for n, d, a, mt in zip(df.name, df.designation, df.agency, df.manager_type)
    ]
    df["source"] = "padus"
    df["source_key"] = [make_key("padus", n, c, d) for n, c, d in zip(df.name, df.agency_code, df.designation)]
    df["url"] = None
    df["phone"] = None
    df["sources"] = [[{"source": "PAD-US", "key": k}] for k in df.source_key]
    return finalize(df, stats)


# ---------------------------------------------------------------------------
# Georgia DNR lands (GeoJSON from download_dnr.py)
# ---------------------------------------------------------------------------
def read_dnr(stats):
    if not config.DNR_GEOJSON.exists():
        print(f"! DNR lands file not found at {config.DNR_GEOJSON} — skipping (run download_dnr.py).")
        return empty_frame()
    print(f"Reading GA DNR lands: {config.DNR_GEOJSON.name}")
    raw = gpd.read_file(config.DNR_GEOJSON)
    if raw.crs is None:
        raw = raw.set_crs(WGS84)   # GeoJSON is WGS84 by definition

    fields = config.DNR_FIELDS
    cols = raw.columns
    name_col = pick_field(cols, fields["name"], "DNR name")
    type_col = pick_field(cols, fields["type"], "DNR property type", required=False)
    div_col = pick_field(cols, fields["division"], "DNR division", required=False)
    url_col = pick_field(cols, fields["url"], "DNR url", required=False)

    def column(col):
        return raw[col].map(clean) if col else pd.Series(None, index=raw.index, dtype=object)

    df = gpd.GeoDataFrame({
        "name": column(name_col),
        "prop_type": column(type_col),
        "division": column(div_col),
        "url": column(url_col),
    }, geometry=raw.geometry.make_valid(), crs=raw.crs)

    missing = df["name"].isna()
    stats["no_name"] += int(missing.sum())
    df = df[~missing]
    df = df.dissolve(by=["name", "prop_type"], as_index=False, dropna=False, aggfunc="first")

    df["agency"] = [config.DNR_DIVISION_NAMES.get((d or "").upper(), config.DNR_DEFAULT_AGENCY)
                    for d in df.division]
    df["land_type"] = [infer_land_type(n, t, fallback="State Conservation Land")
                       for n, t in zip(df.name, df.prop_type)]
    df["source"] = "gadnr"
    df["source_key"] = [make_key("gadnr", n, t) for n, t in zip(df.name, df.prop_type)]
    df["phone"] = None
    df["sources"] = [[{"source": "GA DNR Lands", "key": k}] for k in df.source_key]
    return finalize(df, stats)


# ---------------------------------------------------------------------------
# Shared geometry processing
# ---------------------------------------------------------------------------
def finalize(df, stats):
    """Reproject, repair, measure, and simplify. Returns OUTPUT_COLUMNS."""
    df = df.to_crs(WGS84)
    df["geometry"] = gpd.GeoSeries([to_multipolygon(g) for g in df.geometry], index=df.index, crs=WGS84)
    empty = df.geometry.isna() | df.geometry.is_empty
    stats["empty_geometry"] += int(empty.sum())
    df = df[~empty].copy()

    ea = df.geometry.to_crs(EQUAL_AREA_CRS)
    df["acres"] = (ea.area / SQ_METERS_PER_ACRE).round(2)
    small = df["acres"] < config.MIN_ACRES
    stats["too_small"] += int(small.sum())
    df, ea = df[~small].copy(), ea[~small]

    # Centroid, moved inside the shape when the centroid falls outside it
    # (common for crescent-shaped or multi-part areas).
    centers = [c if g.contains(c) else g.representative_point() for g, c in zip(ea, ea.centroid)]
    df["centroid"] = list(gpd.GeoSeries(centers, index=ea.index, crs=EQUAL_AREA_CRS).to_crs(WGS84))
    df["geom_ea"] = list(ea)   # full-detail equal-area geometry, used by county/dedupe/water steps

    simplified = df.geometry.simplify(config.SIMPLIFY_TOLERANCE_DEG, preserve_topology=True)
    # Tiny areas can simplify away entirely; keep the original shape for those.
    df["geometry"] = gpd.GeoSeries(
        [to_multipolygon(s) or orig for s, orig in zip(simplified, df.geometry)], index=df.index, crs=WGS84
    )
    return df[OUTPUT_COLUMNS]


def assign_counties(df):
    """Spatial join with county polygons. Keeps every county holding >= COUNTY_MIN_SHARE of the area."""
    src = find_vector_source(config.COUNTIES_PATH)
    if src is None:
        print(f"! Counties file not found at {config.COUNTIES_PATH} — county will be empty.")
        df["county"] = None
        return df

    counties = gpd.read_file(src)
    name_col = pick_field(counties.columns, ["NAME", "NAMELSAD", "COUNTY", "County"], "county name")
    state_col = pick_field(counties.columns, ["STATEFP", "STATE_FIPS", "STATEFP20"], "state FIPS", required=False)
    if state_col:
        counties = counties[counties[state_col].astype(str).str.zfill(2) == "13"]   # 13 = Georgia
    counties = counties.to_crs(EQUAL_AREA_CRS).reset_index(drop=True)
    counties["geometry"] = counties.geometry.make_valid()
    county_names = [re.sub(r"\s+County$", "", str(n)) for n in counties[name_col]]

    ea = gpd.GeoSeries(df["geom_ea"].values, crs=EQUAL_AREA_CRS)
    area_pos, county_pos = counties.sindex.query(ea, predicate="intersects")
    shares = defaultdict(list)
    for a, c in zip(area_pos, county_pos):
        geom = ea.iloc[a]
        share = geom.intersection(counties.geometry.iloc[c]).area / geom.area if geom.area else 0
        shares[a].append((share, county_names[c]))

    result = []
    for pos in range(len(ea)):
        hits = shares.get(pos, [])
        keep = sorted({name for share, name in hits if share >= config.COUNTY_MIN_SHARE})
        if not keep and hits:
            keep = [max(hits)[1]]
        text = ", ".join(keep)
        while len(text) > 255:   # column limit; drop names from the end
            text = text.rsplit(", ", 1)[0]
        result.append(text or None)
    df["county"] = result
    return df


def load_all():
    """Run step 1. Returns (GeoDataFrame, stats Counter)."""
    stats = Counter()
    frames = [f for f in (read_padus(stats), read_dnr(stats)) if len(f)]
    if not frames:
        raise SystemExit("No source data found in raw_data/. See README.md for what to download.")
    df = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), geometry="geometry", crs=WGS84)

    # Defensive: two records that differ only by case/spacing would share a key.
    before = len(df)
    df = df.sort_values("acres", ascending=False).drop_duplicates("source_key").reset_index(drop=True)
    stats["duplicate_keys"] += before - len(df)

    df = assign_counties(df)
    return df, stats


def add_agency_websites(df):
    """Fill in the managing agency's homepage when a source has no URL for an area."""
    df["url"] = [u or config.AGENCY_WEBSITES.get(a) for u, a in zip(df["url"], df["agency"])]
    return df


if __name__ == "__main__":
    data, counts = load_all()
    print(f"\n{len(data)} areas imported")
    print(data.groupby(["source", "land_type"]).size().to_string())
    print("Skipped:", dict(counts))
