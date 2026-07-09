"""
Load and clean the education-institute registry.

Source file: ``data/edu_institutes.xlsx`` (sheet "All", 36k+ rows, one row per
institute identified by its EIIN).

Cleaning performed here:
    * trim stray whitespace ("SECONDARY " -> "SECONDARY")
    * fix known typos ("C0-EDUCATION" -> "CO-EDUCATION")
    * human-friendly casing for categorical columns
    * snake_case column names
    * derive ``division`` from the district (via the bundled GeoJSON)
    * normalise mobile numbers back to the leading-zero BD format

The cleaned frame is cached to ``data/processed/institutes_clean.csv`` so
subsequent app restarts skip the (slow) Excel parse.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from utils.geo import district_to_division

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RAW_XLSX = DATA_DIR / "edu_institutes.xlsx"
CACHE_CSV = DATA_DIR / "processed" / "institutes_clean.csv"

# Raw header -> clean snake_case name
COLUMN_MAP = {
    "DISTRICT": "district",
    "UPAZILA/THANA": "upazila",
    "INSTITUTE TYPE": "type",
    "INSTITUTE LEVEL": "level",
    "EIIN": "eiin",
    "INSTITUTE NAME": "name",
    "ADDRESS": "address",
    "POST": "post_office",
    "MOBAILE": "mobile",  # typo in source header
    "MANAGEMENT": "management",
    "MPO": "mpo",
    "STUDY TYPE": "study_type",
    "AREA": "area",
    "GEOGRPY": "geography",  # typo in source header
}

# Columns whose values are shouty ALL-CAPS in the source -> title-case them
TITLE_CASE_COLS = ["type", "level", "management", "study_type", "area", "geography"]

CATEGORICALS = [
    "division", "district", "upazila", "type", "level",
    "management", "mpo", "study_type", "area", "geography",
]


def _format_mobile(value) -> str:
    """Restore the leading zero Excel stripped from BD mobile numbers."""
    digits = "".join(ch for ch in str(value) if ch.isdigit())
    if not digits:
        return ""
    if len(digits) == 10:  # 1XXXXXXXXX -> 01XXXXXXXXX
        return "0" + digits
    return digits


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=COLUMN_MAP)

    # Trim whitespace on every text column.
    for col in df.columns:
        if df[col].dtype == object or str(df[col].dtype) == "str":
            df[col] = df[col].astype("string").str.strip()

    # Friendly casing for categorical values.
    for col in TITLE_CASE_COLS:
        df[col] = df[col].str.title()

    df["study_type"] = df["study_type"].replace(
        {"C0-Education Separate": "Co-Education Separate"}
    )
    df["management"] = df["management"].replace({"Government Primary": "Govt. Primary"})

    # Fill the few gaps so filters/groupbys never drop rows silently.
    for col in ["level", "study_type", "area", "geography"]:
        df[col] = df[col].fillna("Not Specified")
    for col in ["address", "post_office"]:
        df[col] = df[col].fillna("")

    df["mobile"] = df["mobile"].map(_format_mobile)
    df["division"] = df["district"].map(district_to_division())
    df["eiin"] = df["eiin"].astype("int64")

    ordered = [
        "eiin", "name", "division", "district", "upazila", "type", "level",
        "management", "mpo", "study_type", "area", "geography",
        "address", "post_office", "mobile",
    ]
    return df[ordered]


@lru_cache(maxsize=1)
def load_data() -> pd.DataFrame:
    """Return the cleaned dataset (cached in memory for the app lifetime)."""
    if CACHE_CSV.exists():
        df = pd.read_csv(CACHE_CSV, dtype={"mobile": "string"})
    else:
        df = pd.read_excel(RAW_XLSX, sheet_name="All")
        df = _clean(df)
        CACHE_CSV.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(CACHE_CSV, index=False)

    for col in CATEGORICALS:
        df[col] = df[col].astype("category")
    return df


def dataset_summary() -> dict:
    """Headline numbers used by the navbar/README; cheap to recompute."""
    df = load_data()
    return {
        "rows": len(df),
        "districts": df["district"].nunique(),
        "upazilas": df["upazila"].nunique(),
        "types": df["type"].nunique(),
    }
