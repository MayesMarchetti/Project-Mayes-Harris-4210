"""
Step 2 — Merge records that describe the same place in different sources.

Two records from different sources are treated as one area when they
intersect AND either:
  * their normalized names match ("Pinelog WMA" == "Pinelog Wildlife Management Area"), or
  * their shared area is >= DEDUPE_MIN_OVERLAP (80%) of the larger one.
The record from the higher-priority source (config.SOURCE_PRIORITY) is kept;
the other's sources are added to it and its missing fields are filled in.

Also merges the optional WMA CSV (phone, official acreage, map link) by name.

Run alone:  python pipeline/dedupe.py
"""
import importlib
from collections import Counter

import geopandas as gpd
import pandas as pd

import config
from common import EQUAL_AREA_CRS, WGS84, clean, normalize_name


def _to_frame(records, crs=WGS84):
    return gpd.GeoDataFrame(pd.DataFrame.from_records(records), geometry="geometry", crs=crs)


def dedupe(df, stats):
    df = df.reset_index(drop=True)
    records = df.to_dict("records")
    priority = {s: i for i, s in enumerate(config.SOURCE_PRIORITY)}
    rank = [priority.get(r["source"], len(priority)) for r in records]
    names = [normalize_name(r["name"]) for r in records]
    ea = gpd.GeoSeries([r["geom_ea"] for r in records], crs=EQUAL_AREA_CRS)

    # For each lower-priority record, find the best higher-priority match.
    best = {}
    left, right = ea.sindex.query(ea, predicate="intersects")
    for i, j in zip(left, right):
        if i == j or records[i]["source"] == records[j]["source"] or rank[i] <= rank[j]:
            continue
        a, b = ea.iloc[i], ea.iloc[j]
        larger = max(a.area, b.area)
        overlap = a.intersection(b).area / larger if larger else 0
        same_name = bool(names[i]) and names[i] == names[j]
        if same_name or overlap >= config.DEDUPE_MIN_OVERLAP:
            score = (same_name, overlap)
            if i not in best or score > best[i][0]:
                best[i] = (score, j)

    def keeper(idx):
        while idx in best:   # follow chains if a match was itself merged away
            idx = best[idx][1]
        return idx

    for i in best:
        k = keeper(i)
        target, other = records[k], records[i]
        target["sources"] = target["sources"] + other["sources"]
        for col in ("url", "phone", "agency"):
            if not clean(target.get(col)) and clean(other.get(col)):
                target[col] = other[col]
        if target["land_type"] in config.GENERIC_LAND_TYPES and other["land_type"] not in config.GENERIC_LAND_TYPES:
            target["land_type"] = other["land_type"]
        if not clean(target.get("county")) and clean(other.get("county")):
            target["county"] = other["county"]

    stats["merged_duplicates"] += len(best)
    kept = [r for idx, r in enumerate(records) if idx not in best]
    return _to_frame(kept, df.crs)


def apply_wma_csv(df, stats):
    """Attach phone, official acreage, and map link from the optional WMA CSV."""
    if not config.WMA_CSV.exists():
        return df
    print(f"Reading WMA CSV: {config.WMA_CSV.name}")
    csv = pd.read_csv(config.WMA_CSV, dtype=str)
    cols = config.WMA_CSV_COLUMNS

    records = df.to_dict("records")
    by_name = {}
    for idx, r in enumerate(records):
        by_name.setdefault(normalize_name(r["name"]), []).append(idx)

    for _, row in csv.iterrows():
        name = clean(row.get(cols["name"]))
        matches = by_name.get(normalize_name(name)) if name else None
        if not matches:
            stats["wma_csv_unmatched"] += 1
            continue
        # Prefer a record already typed as a WMA, then the largest.
        idx = max(matches, key=lambda m: (records[m]["land_type"] == "Wildlife Management Area", records[m]["acres"]))
        r = records[idx]
        acres = clean(row.get(cols["acres"]))
        try:
            # The CSV's official acreage replaces the acreage computed from geometry.
            r["acres"] = round(float(acres.replace(",", "")), 2) if acres else r["acres"]
        except ValueError:
            pass
        r["phone"] = clean(row.get(cols["phone"])) or r.get("phone")
        r["url"] = clean(r.get("url")) or clean(row.get(cols["map_url"]))
        if r["land_type"] in config.GENERIC_LAND_TYPES:
            r["land_type"] = "Wildlife Management Area"
        r["sources"] = r["sources"] + [{"source": "GA WMA CSV", "key": name}]
    return _to_frame(records, df.crs)


if __name__ == "__main__":
    importer = importlib.import_module("import")
    data, counts = importer.load_all()
    data = apply_wma_csv(dedupe(data, counts), counts)
    print(f"\n{len(data)} areas after dedupe")
    print("Stats:", dict(counts))
