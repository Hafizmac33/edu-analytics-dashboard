"""
Central filtering engine.

Three layers of state can narrow the dataset, and every chart/table goes
through :func:`apply_filters` so they always agree with each other:

1. **Sidebar filters** – multi-select dropdowns stored in ``store-filters``.
2. **Cross-filter** – set by clicking chart elements, stored in
   ``store-crossfilter`` as ``{column: value}``.
3. **Search** – free text from the navbar, stored in ``store-search``.

Power BI-style highlighting: the chart that *owns* a cross-filter key passes
``exclude=<its column>`` so it keeps showing every category (dimmed vs.
highlighted) while all other visuals are actually filtered.
"""

from __future__ import annotations

import pandas as pd

# Sidebar filter definitions: store key -> (dataframe column, label)
SIDEBAR_FILTERS = {
    "division": ("division", "Division"),
    "district": ("district", "District"),
    "type": ("type", "Institute type"),
    "management": ("management", "Management"),
    "mpo": ("mpo", "MPO status"),
    "study_type": ("study_type", "Study type"),
    "area": ("area", "Area class"),
    "geography": ("geography", "Terrain"),
}

# Columns a chart click may cross-filter on, with display labels for chips.
CROSSFILTER_LABELS = {
    "type": "Type",
    "district": "District",
    "division": "Division",
    "management": "Management",
    "mpo": "MPO",
    "study_type": "Study type",
    "area": "Area",
    "geography": "Terrain",
    "level": "Level",
}

SEARCH_COLUMNS = ["name", "eiin", "address", "post_office", "upazila", "district"]


def apply_filters(
    df: pd.DataFrame,
    filters: dict | None = None,
    crossfilter: dict | None = None,
    search: str | None = None,
    exclude: str | None = None,
) -> pd.DataFrame:
    """Return ``df`` narrowed by every active state layer.

    Parameters
    ----------
    exclude:
        A cross-filter column to *ignore* (used by the visual that owns the
        selection so it can highlight instead of filtering itself away).
    """
    out = df

    # 1) Sidebar multi-selects ------------------------------------------------
    for key, (col, _label) in SIDEBAR_FILTERS.items():
        values = (filters or {}).get(key)
        if values:
            out = out[out[col].isin(values)]

    # 2) Chart cross-filter ---------------------------------------------------
    for col, value in (crossfilter or {}).items():
        if col == exclude or value is None:
            continue
        out = out[out[col] == value]

    # 3) Navbar search --------------------------------------------------------
    # Token-based: every word must appear somewhere in the searchable columns
    # ("rajshahi college" finds "RAJSHAHI CANTONMENT PUBLIC SCHOOL AND COLLEGE").
    query = (search or "").strip().lower()
    if query:
        haystack = out[SEARCH_COLUMNS[0]].astype("string").str.lower()
        for col in SEARCH_COLUMNS[1:]:
            haystack = haystack + " \u241f " + out[col].astype("string").str.lower()
        mask = pd.Series(True, index=out.index)
        for token in query.split():
            mask &= haystack.str.contains(token, regex=False, na=False)
        out = out[mask]

    return out


def toggle_crossfilter(current: dict | None, column: str, value) -> dict:
    """Click behaviour: same value again clears it, otherwise (re)select."""
    current = dict(current or {})
    if current.get(column) == value:
        current.pop(column, None)
    else:
        current[column] = value
    return current


def dropdown_options(df: pd.DataFrame, column: str) -> list[dict]:
    """Sorted ``{label, value}`` options for a categorical column."""
    values = sorted(df[column].dropna().unique().tolist())
    return [{"label": v, "value": v} for v in values]
