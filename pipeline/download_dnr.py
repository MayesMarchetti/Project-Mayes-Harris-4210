"""
Download the Georgia DNR lands layer from its ArcGIS REST endpoint as GeoJSON.

    1. Paste the layer URL into DNR_REST_URL in pipeline/config.py
    2. python pipeline/download_dnr.py

Pages through the layer DNR_PAGE_SIZE (1000) records at a time and writes
raw_data/ga_dnr_lands.geojson (config.DNR_GEOJSON).
"""
import json
import sys
import time

import requests

import config


def get_json(session, url, params, attempts=3):
    """GET with simple retry/backoff. ArcGIS reports errors in the body with HTTP 200."""
    for attempt in range(1, attempts + 1):
        try:
            response = session.get(url, params=params, timeout=120)
            response.raise_for_status()
            data = response.json()
            if "error" in data:
                raise RuntimeError(f"ArcGIS error: {data['error']}")
            return data
        except (requests.RequestException, ValueError, RuntimeError) as exc:
            if attempt == attempts:
                raise
            wait = 2 ** attempt
            print(f"  request failed ({exc}); retrying in {wait}s")
            time.sleep(wait)


def main():
    if not config.DNR_REST_URL:
        sys.exit("Set DNR_REST_URL in pipeline/config.py to the GADNRLands2015 layer URL first.")

    layer_url = config.DNR_REST_URL.rstrip("/")
    if layer_url.endswith("/query"):
        layer_url = layer_url[: -len("/query")]
    query_url = f"{layer_url}/query"
    session = requests.Session()

    # Layer metadata: the object ID field gives a stable sort order for paging.
    meta = get_json(session, layer_url, {"f": "json"})
    oid_field = meta.get("objectIdField") or next(
        (f["name"] for f in meta.get("fields", []) if f.get("type") == "esriFieldTypeOID"), None
    )
    total = get_json(session, query_url, {"where": config.DNR_WHERE, "returnCountOnly": "true", "f": "json"}).get("count")
    print(f"Layer: {meta.get('name', layer_url)} — {total if total is not None else '?'} features")

    features, offset = [], 0
    page_size = config.DNR_PAGE_SIZE
    while True:
        params = {
            "where": config.DNR_WHERE,
            "outFields": "*",
            "outSR": 4326,          # GeoJSON output is always lng/lat WGS84
            "f": "geojson",
            "resultOffset": offset,
            "resultRecordCount": page_size,
        }
        if oid_field:
            params["orderByFields"] = oid_field
        data = get_json(session, query_url, params)
        page = data.get("features", [])
        features.extend(page)
        print(f"  fetched {len(features)}")

        # Newer servers set exceededTransferLimit when more pages remain.
        exceeded = data.get("exceededTransferLimit") or data.get("properties", {}).get("exceededTransferLimit")
        if not page or (not exceeded and len(page) < page_size):
            break
        offset += len(page)

    config.DNR_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    with open(config.DNR_GEOJSON, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f)
    print(f"Wrote {len(features)} features to {config.DNR_GEOJSON}")
    if total is not None and total != len(features):
        print(f"WARNING: server reported {total} features but {len(features)} were downloaded.")


if __name__ == "__main__":
    main()
