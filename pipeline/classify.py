"""
Step 3 — Tag each area with hunting / fishing / hiking using simple, explainable rules.

Every tag records the rule that produced it in activity_rules, e.g.
  {"hunting": {"rules": ["land_type:Wildlife Management Area"], "confidence": "likely"}}
Rule-based tags are always "likely": they're a starting point, not a guarantee.
Edit the rule lists in config.py to change behavior.

Run alone:  python pipeline/classify.py
"""
import importlib
import re
from collections import Counter

import geopandas as gpd
import pandas as pd

import config
from common import EQUAL_AREA_CRS, SQ_METERS_PER_ACRE, find_vector_source

ACTIVITY_ORDER = ("hunting", "fishing", "hiking")


def load_water():
    """Load optional lake/river polygons (equal-area CRS). Returns None if none are available."""
    parts = []
    for spec in config.WATER_SOURCES:
        src = find_vector_source(spec["path"])
        if src is None:
            continue
        try:
            water = gpd.read_file(src, layer=spec.get("layer"), where=spec.get("where"), bbox=config.GEORGIA_BBOX)
        except Exception as exc:   # missing layer or field names differ between NHD releases
            print(f"! Could not read water layer {spec.get('layer')} from {src.name}: {exc}")
            continue
        water = water.to_crs(EQUAL_AREA_CRS)
        if spec.get("min_acres"):
            water = water[water.area / SQ_METERS_PER_ACRE >= spec["min_acres"]]
        print(f"Water: {len(water)} features from {src.name}:{spec.get('layer')}")
        parts.append(water.geometry)
    if not parts:
        print("! No water layers found — skipping the 'touches water' fishing rule.")
        return None
    return gpd.GeoSeries(pd.concat(parts, ignore_index=True), crs=EQUAL_AREA_CRS)


def areas_touching_water(df, water):
    if water is None or not len(df):
        return set()
    ea = gpd.GeoSeries(df["geom_ea"].values, crs=EQUAL_AREA_CRS)
    hits, _ = water.sindex.query(ea, predicate="dwithin", distance=config.WATER_TOUCH_DISTANCE_M)
    return set(hits.tolist())


def classify(df):
    df = df.reset_index(drop=True)
    touching = areas_touching_water(df, load_water())
    trail_systems = [t.lower() for t in config.KNOWN_TRAIL_SYSTEMS]

    activities, rules, confidence = [], [], []
    for pos, row in enumerate(df.itertuples(index=False)):
        tags = {}

        def tag(activity, rule):
            tags.setdefault(activity, []).append(rule)

        land_type = row.land_type or ""
        name = (row.name or "").lower()
        source_names = {s.get("source") for s in (row.sources or [])}

        # Hunting
        if land_type in config.HUNTING_LAND_TYPES:
            tag("hunting", f"land_type:{land_type}")
        if "GA WMA CSV" in source_names:
            tag("hunting", "listed_in_wma_csv")

        # Fishing
        if land_type in config.FISHING_LAND_TYPES:
            tag("fishing", f"land_type:{land_type}")
        if pos in touching:
            tag("fishing", "boundary_touches_water")
        if re.search(config.WATER_NAME_PATTERN, name):
            tag("fishing", "name_mentions_water")

        # Hiking
        if land_type in config.HIKING_LAND_TYPES:
            tag("hiking", f"land_type:{land_type}")
        if re.search(config.TRAIL_NAME_PATTERN, name):
            tag("hiking", "name_mentions_trail")
        if any(t in name for t in trail_systems):
            tag("hiking", "known_trail_system")

        ordered = [a for a in ACTIVITY_ORDER if a in tags]
        activities.append(ordered)
        rules.append({a: {"rules": tags[a], "confidence": "likely"} for a in ordered})
        confidence.append("likely" if ordered else "none")

    df["activities"] = activities
    df["activity_rules"] = rules
    df["activity_confidence"] = confidence
    return df


if __name__ == "__main__":
    importer = importlib.import_module("import")
    from dedupe import apply_wma_csv, dedupe

    data, counts = importer.load_all()
    data = classify(apply_wma_csv(dedupe(data, counts), counts))
    tally = Counter(a for acts in data["activities"] for a in acts)
    print(f"\n{len(data)} areas classified: {dict(tally)}; untagged: {sum(not a for a in data['activities'])}")
