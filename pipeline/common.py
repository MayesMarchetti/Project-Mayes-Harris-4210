"""Small helpers shared by the pipeline steps."""
from __future__ import annotations

import math
import re
from pathlib import Path

import shapely
from shapely.geometry import MultiPolygon, Polygon

import config

WGS84 = "EPSG:4326"
EQUAL_AREA_CRS = "EPSG:5070"   # NAD83 / CONUS Albers (meters): accurate areas, distances, centroids
SQ_METERS_PER_ACRE = 4046.8564224


def clean(value):
    """Return a stripped string, or None for empty/NaN values."""
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    text = str(value).strip()
    return text or None


def find_vector_source(path) -> Path | None:
    """Resolve a file path, or the first vector dataset inside a folder."""
    path = Path(path)
    if not path.exists():
        return None
    if path.is_file() or path.suffix.lower() == ".gdb":
        return path
    for pattern in ("*.gdb", "*.gpkg", "*.shp", "*.geojson", "*.json"):
        matches = sorted(path.glob(pattern))
        if matches:
            return matches[0]
    return None


def pick_field(columns, candidates, label, required=True):
    """Return the first candidate column that exists (case-insensitive)."""
    by_lower = {str(c).lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in by_lower:
            return by_lower[candidate.lower()]
    if required:
        raise KeyError(
            f"Could not find the {label} field. Tried {candidates}. "
            f"Columns in the file: {sorted(map(str, columns))}. Add the right name in pipeline/config.py."
        )
    return None


def to_multipolygon(geom):
    """Make a geometry valid and return it as a MultiPolygon (or None if nothing is left)."""
    if geom is None or geom.is_empty:
        return None
    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    geom = shapely.force_2d(geom)
    if isinstance(geom, MultiPolygon):
        return geom
    if isinstance(geom, Polygon):
        return MultiPolygon([geom])
    # GeometryCollection from make_valid: keep only the polygon parts
    polygons = []
    for part in shapely.get_parts(geom):
        if isinstance(part, Polygon):
            polygons.append(part)
        elif isinstance(part, MultiPolygon):
            polygons.extend(part.geoms)
    return MultiPolygon(polygons) if polygons else None


def normalize_name(name) -> str:
    """Lowercase a name and strip generic words, for matching across sources."""
    text = (clean(name) or "").lower().replace("&", " and ")
    for pattern in config.NAME_STRIP_PATTERNS:
        text = re.sub(pattern, " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())
