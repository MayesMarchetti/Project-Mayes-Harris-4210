"""
Run the whole pipeline and load the results into MySQL.

    python pipeline/build_db.py

Steps: import -> dedupe (+ WMA CSV) -> classify -> upsert into `areas`
       -> write `area_activities` -> describe.

Re-running is safe: rows are matched on source_key with
INSERT ... ON DUPLICATE KEY UPDATE, so existing rows are updated, not duplicated.
The upsert never touches description/description_source, and describe.py only
rewrites rows whose description_source is 'template'. Your manual edits are kept.

Note: areas that disappear from the source data are NOT deleted automatically.
"""
import importlib
import json
import time

from shapely.geometry import mapping
from sqlalchemy import text

import config
from classify import classify
from db import get_engine
from dedupe import apply_wma_csv, dedupe
from describe import update_descriptions

importer = importlib.import_module("import")   # "import" is a keyword, so no plain import statement

COLUMNS = ["source_key", "name", "land_type", "agency", "county", "acres", "centroid", "boundary",
           "url", "phone", "sources"]
GEOMETRY_COLUMNS = {"centroid", "boundary"}
JSON_COLUMNS = {"sources"}


def value_expr(col, i):
    param = f":{col}_{i}"
    if col in GEOMETRY_COLUMNS:
        # GeoJSON is [lng, lat]; ST_GeomFromGeoJSON converts it to MySQL's lat-lng
        # axis order for SRID 4326. Never hand-build WKT for these columns.
        return f"ST_GeomFromGeoJSON({param}, 1, 4326)"
    if col in JSON_COLUMNS:
        return f"CAST({param} AS JSON)"
    return param


def upsert_statement(n_rows):
    """Multi-row INSERT ... ON DUPLICATE KEY UPDATE with bound parameters (no values in the SQL text)."""
    values = ",\n".join("(" + ", ".join(value_expr(c, i) for c in COLUMNS) + ")" for i in range(n_rows))
    updates = ", ".join(f"{c} = new.{c}" for c in COLUMNS if c != "source_key")
    return text(f"INSERT INTO areas ({', '.join(COLUMNS)}) VALUES {values} AS new ON DUPLICATE KEY UPDATE {updates}")


def flatten(batch):
    return {f"{col}_{i}": row[col] for i, row in enumerate(batch) for col in COLUMNS}


def to_db_row(r):
    def trim(value, limit):
        value = value if isinstance(value, str) and value.strip() else None
        return value[:limit] if value else None

    return {
        "source_key": r["source_key"],
        "name": trim(r["name"], 255),
        "land_type": trim(r["land_type"], 100),
        "agency": trim(r["agency"], 255),
        "county": trim(r.get("county"), 255),
        "acres": round(float(r["acres"]), 2) if r.get("acres") is not None else None,
        "centroid": json.dumps(mapping(r["centroid"])),
        "boundary": json.dumps(mapping(r["geometry"])),
        "url": trim(r.get("url"), 500),
        "phone": trim(r.get("phone"), 50),
        "sources": json.dumps(r["sources"]),
    }


def load_into_mysql(engine, rows):
    """Upsert in batches inside one transaction. Failing batches are retried row by row."""
    inserted = updated = 0
    errors = []
    with engine.begin() as conn:
        existing = {k for (k,) in conn.execute(text("SELECT source_key FROM areas"))}
        for start in range(0, len(rows), config.DB_BATCH_SIZE):
            batch = rows[start:start + config.DB_BATCH_SIZE]
            try:
                with conn.begin_nested():   # SAVEPOINT: a bad batch doesn't undo earlier ones
                    conn.execute(upsert_statement(len(batch)), flatten(batch))
                ok = batch
            except Exception:
                ok = []
                for row in batch:
                    try:
                        with conn.begin_nested():
                            conn.execute(upsert_statement(1), flatten([row]))
                        ok.append(row)
                    except Exception as exc:
                        errors.append((row["source_key"], str(exc).splitlines()[0][:200]))
            for row in ok:
                if row["source_key"] in existing:
                    updated += 1
                else:
                    inserted += 1
            print(f"  loaded {min(start + len(batch), len(rows))}/{len(rows)}")
    return inserted, updated, errors


def load_area_activities(engine, records):
    """Write one area_activities row per area per activity (Core C1).

    `rule` is the first rule that tagged it (classify.py lists them in order).
    Re-running is safe: the primary key (area_id, activity_id) plus
    ON DUPLICATE KEY UPDATE means a tag is updated, never duplicated. Rule-based
    ('likely') tags the classifier no longer makes are removed; a tag someone
    marked 'confirmed' by hand is never touched.
    """
    with engine.begin() as conn:
        area_ids = dict(conn.execute(text("SELECT source_key, id FROM areas")).all())
        activity_ids = dict(conn.execute(text("SELECT slug, id FROM activities")).all())
        rows, stale = [], []
        for r in records:
            area_id = area_ids.get(r["source_key"])
            if area_id is None:
                continue          # this area failed to load; its error is in the summary
            for slug in r["activities"]:
                rows.append({"area_id": area_id, "activity_id": activity_ids[slug],
                             "rule": r["activity_rules"][slug]["rules"][0][:100]})
            for slug, activity_id in activity_ids.items():
                if slug not in r["activities"]:
                    stale.append({"area_id": area_id, "activity_id": activity_id})
        if stale:
            conn.execute(text("DELETE FROM area_activities WHERE area_id = :area_id "
                              "AND activity_id = :activity_id AND confidence = 'likely'"), stale)
        if rows:
            conn.execute(text("INSERT INTO area_activities (area_id, activity_id, rule) "
                              "VALUES (:area_id, :activity_id, :rule) AS new "
                              "ON DUPLICATE KEY UPDATE rule = new.rule"), rows)
    return len(rows)


def main():
    started = time.time()
    print("Step 1/4: import")
    df, stats = importer.load_all()
    print(f"  {len(df)} areas")

    print("Step 2/4: dedupe")
    df = apply_wma_csv(dedupe(df, stats), stats)
    df = importer.add_agency_websites(df)
    print(f"  {len(df)} areas after merging {stats['merged_duplicates']} duplicates")

    print("Step 3/4: classify")
    df = classify(df)

    print("Loading into MySQL")
    engine = get_engine(pool_size=1)
    records = df.to_dict("records")
    rows = [to_db_row(r) for r in records]
    inserted, updated, errors = load_into_mysql(engine, rows)
    tags = load_area_activities(engine, records)

    print("Step 4/4: describe")
    written, manual = update_descriptions(engine)

    skipped = {k: v for k, v in stats.items() if k != "merged_duplicates" and v}
    print("\n=== Summary ===")
    print(f"Inserted:            {inserted}")
    print(f"Updated:             {updated}")
    print(f"Skipped:             {sum(skipped.values())}  {skipped if skipped else ''}")
    print(f"Merged duplicates:   {stats['merged_duplicates']}")
    print(f"Errors:              {len(errors)}")
    print(f"Activity tags:       {tags} rows in area_activities")
    for key, message in errors[:20]:
        print(f"  - {key}: {message}")
    if len(errors) > 20:
        print(f"  ... and {len(errors) - 20} more")
    print(f"Descriptions written: {written} (manual descriptions kept: {manual})")
    print(f"Done in {time.time() - started:.0f}s")


if __name__ == "__main__":
    main()
