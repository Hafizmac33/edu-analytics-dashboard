"""
Institutions page — the record-level explorer.

* Server-side pagination + sorting (only the visible page is shipped to the
  browser, so 36k rows stay snappy).
* The navbar search box drives this table (name, EIIN, address, post office,
  upazila or district).
* "Export CSV" downloads exactly what the current filters + search produce.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd
from dash import (
    Input, Output, State, callback, dash_table, dcc, html, register_page,
)

from utils.data_loader import load_data
from utils.filters import apply_filters
from utils.theme import FONT_STACK

register_page(__name__, path="/institutions", name="Institutions",
              title="EduAtlas · Institutions")

DF = load_data()

TABLE_COLUMNS = [
    {"id": "eiin", "name": "EIIN"},
    {"id": "name", "name": "Institute name"},
    {"id": "district", "name": "District"},
    {"id": "upazila", "name": "Upazila / Thana"},
    {"id": "type", "name": "Type"},
    {"id": "level", "name": "Level"},
    {"id": "management", "name": "Management"},
    {"id": "mpo", "name": "MPO"},
    {"id": "study_type", "name": "Study type"},
    {"id": "mobile", "name": "Mobile"},
]


def layout(**_kwargs):
    return html.Div(
        className="page",
        children=[
            html.Div(
                className="page-head",
                children=[
                    html.H2("Institutions"),
                    html.P(
                        "Every registered institute in the current filter. "
                        "Use the search box in the top bar to find a specific "
                        "record; click a column header to sort.",
                        className="page-caption",
                    ),
                ],
            ),
            html.Div(
                className="card table-card",
                children=[
                    html.Div(
                        className="card-toolbar",
                        children=[
                            html.Div(id="tbl-count", className="table-count"),
                            html.Div(
                                className="toolbar-right",
                                children=[
                                    html.Label("Rows", className="rows-label"),
                                    dcc.Dropdown(
                                        id="tbl-page-size",
                                        options=[{"label": str(n), "value": n}
                                                 for n in (10, 15, 25, 50)],
                                        value=15, clearable=False,
                                        className="pagesize-dd",
                                    ),
                                    html.Button(
                                        "Export CSV", id="btn-export-table",
                                        className="btn btn-primary",
                                    ),
                                    dcc.Download(id="dl-table"),
                                ],
                            ),
                        ],
                    ),
                    dash_table.DataTable(
                        id="tbl-institutes",
                        columns=TABLE_COLUMNS,
                        page_current=0,
                        page_size=15,
                        page_action="custom",   # server-side pagination
                        sort_action="custom",   # server-side sorting
                        sort_mode="single",
                        cell_selectable=False,
                        style_as_list_view=True,
                        css=[{"selector": ".dash-spreadsheet",
                              "rule": "font-variant-numeric: tabular-nums;"}],
                        style_table={"overflowX": "auto"},
                        style_cell={
                            "fontFamily": FONT_STACK,
                            "fontSize": "12.5px",
                            "padding": "9px 12px",
                            "backgroundColor": "transparent",
                            "color": "var(--ink)",
                            "border": "none",
                            "borderBottom": "1px solid var(--border)",
                            "textAlign": "left",
                            "maxWidth": "340px",
                            "overflow": "hidden",
                            "textOverflow": "ellipsis",
                        },
                        style_header={
                            "backgroundColor": "var(--surface-2)",
                            "color": "var(--muted)",
                            "fontWeight": "600",
                            "textTransform": "uppercase",
                            "fontSize": "10.5px",
                            "letterSpacing": "0.06em",
                            "border": "none",
                        },
                        style_cell_conditional=[
                            {"if": {"column_id": "eiin"},
                             "fontFamily": "'JetBrains Mono', monospace",
                             "width": "90px"},
                            {"if": {"column_id": "mobile"},
                             "fontFamily": "'JetBrains Mono', monospace"},
                        ],
                        style_data_conditional=[
                            {"if": {"state": "active"},
                             "backgroundColor": "transparent",
                             "border": "1px solid var(--primary)"},
                        ],
                    ),
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
def _current_view(filters, crossfilter, search) -> pd.DataFrame:
    return apply_filters(DF, filters, crossfilter, search=search)


@callback(
    Output("tbl-institutes", "data"),
    Output("tbl-institutes", "page_count"),
    Output("tbl-count", "children"),
    Input("tbl-institutes", "page_current"),
    Input("tbl-institutes", "page_size"),
    Input("tbl-institutes", "sort_by"),
    Input("store-filters", "data"),
    Input("store-crossfilter", "data"),
    Input("store-search", "data"),
)
def update_table(page_current, page_size, sort_by, filters, crossfilter, search):
    d = _current_view(filters, crossfilter, search)

    if sort_by:  # server-side sort
        col = sort_by[0]["column_id"]
        d = d.sort_values(col, ascending=sort_by[0]["direction"] == "asc",
                          kind="mergesort")

    total = len(d)
    page_count = max(1, -(-total // page_size))  # ceil division
    page_current = min(page_current, page_count - 1)
    start = page_current * page_size
    page = d.iloc[start:start + page_size]

    shown_from = start + 1 if total else 0
    noun = "institute" if total == 1 else "institutes"
    label = (f"{total:,} {noun} · showing "
             f"{shown_from:,}–{min(start + page_size, total):,}")
    return page.to_dict("records"), page_count, label


@callback(
    Output("tbl-institutes", "page_size"),
    Output("tbl-institutes", "page_current"),
    Input("tbl-page-size", "value"),
    Input("store-filters", "data"),
    Input("store-crossfilter", "data"),
    Input("store-search", "data"),
)
def reset_paging(page_size, *_state_changes):
    """New page size or any filter change jumps back to the first page."""
    return page_size or 15, 0


@callback(
    Output("dl-table", "data"),
    Input("btn-export-table", "n_clicks"),
    State("store-filters", "data"),
    State("store-crossfilter", "data"),
    State("store-search", "data"),
    prevent_initial_call=True,
)
def export_table(_clicks, filters, crossfilter, search):
    d = _current_view(filters, crossfilter, search)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    return dcc.send_data_frame(
        d.to_csv, f"institutes_filtered_{stamp}.csv", index=False)
