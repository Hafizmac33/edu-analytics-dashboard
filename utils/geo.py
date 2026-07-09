"""
Geo assets for the map visuals.

The bundled GeoJSON (``data/bd_districts.geojson``) contains the 64 districts
of Bangladesh with names normalised to match the dataset spellings
(e.g. Chattogram, Cumilla, Bogura). Geometry is pre-simplified (~250 KB) so
the choropleth stays fast in the browser.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

GEOJSON_PATH = DATA_DIR / "bd_districts.geojson"
CENTROIDS_PATH = DATA_DIR / "bd_district_centroids.json"


@lru_cache(maxsize=1)
def load_geojson() -> dict:
    """Return the district-level GeoJSON FeatureCollection (cached)."""
    with open(GEOJSON_PATH, encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def district_centroids() -> dict[str, tuple[float, float]]:
    """district name -> (lat, lon) representative point."""
    with open(CENTROIDS_PATH, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {name: (lat, lon) for name, (lat, lon) in raw.items()}


@lru_cache(maxsize=1)
def district_to_division() -> dict[str, str]:
    """district name -> administrative division (from GeoJSON properties)."""
    return {
        feat["properties"]["district"]: feat["properties"]["division"]
        for feat in load_geojson()["features"]
    }
