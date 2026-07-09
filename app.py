"""
EduAtlas — Bangladesh Education Analytics Dashboard
====================================================

App shell and global behaviour. Individual views live in ``pages/`` and are
auto-registered through Dash Pages; shared UI pieces live in ``components/``.

Global state (dcc.Store):
    store-theme        "light" | "dark"      (persisted in localStorage)
    store-filters      sidebar dropdown selections
    store-crossfilter  {column: value} set by clicking chart elements
    store-search       navbar search text (drives the Institutions table)

Run locally:      python app.py         ->  http://127.0.0.1:8050
Run in prod:      gunicorn app:server
"""

from __future__ import annotations

import datetime as dt

import dash
from dash import (
    ALL, Input, Output, State, callback, clientside_callback,
    ctx, dcc, html, no_update, page_container,
)

from components.navbar import navbar
from components.sidebar import sidebar
from utils.data_loader import load_data
from utils.filters import CROSSFILTER_LABELS, apply_filters

app = dash.Dash(
    __name__,
    use_pages=True,
    suppress_callback_exceptions=True,
    title="EduAtlas · Bangladesh Education Analytics",
    update_title=None,
    meta_tags=[
        {"name": "viewport",
         "content": "width=device-width, initial-scale=1"},
    ],
)
server = app.server  # exposed for gunicorn / production servers

DF = load_data()

# ---------------------------------------------------------------------------
# Layout shell
# ---------------------------------------------------------------------------
app.layout = html.Div(
    id="app-root",
    children=[
        dcc.Location(id="url"),
        # -- global state ----------------------------------------------------
        dcc.Store(id="store-theme", storage_type="local"),
        dcc.Store(id="store-filters", storage_type="session"),
        dcc.Store(id="store-crossfilter", data={}, storage_type="memory"),
        dcc.Store(id="store-search", storage_type="memory"),
        dcc.Download(id="dl-global"),
        html.Div(id="theme-sink", style={"display": "none"}),

        # -- chrome ----------------------------------------------------------
        navbar(),
        html.Div(id="sidebar-overlay"),
        html.Div(
            className="shell",
            children=[
                sidebar(),
                html.Main(
                    className="main",
                    children=[
                        html.Div(id="xf-chip-bar", className="chip-bar"),
                        page_container,
                        html.Footer(
                            className="app-footer",
                            children=[
                                html.Span("EduAtlas · built with Dash & Plotly"),
                                html.Span(
                                    "Data: Bangladesh education institute "
                                    "registry (EIIN)"),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)


# ---------------------------------------------------------------------------
# Theme: toggle button -> store -> <html data-theme> attribute
# ---------------------------------------------------------------------------
clientside_callback(
    """
    function(nClicks, current) {
        let theme = current || 'light';
        if (nClicks) { theme = theme === 'light' ? 'dark' : 'light'; }
        return theme;
    }
    """,
    Output("store-theme", "data"),
    Input("btn-theme", "n_clicks"),
    State("store-theme", "data"),
)

clientside_callback(
    """
    function(theme) {
        document.documentElement.setAttribute('data-theme', theme || 'light');
        return '';
    }
    """,
    Output("theme-sink", "children"),
    Input("store-theme", "data"),
)


# ---------------------------------------------------------------------------
# Navbar search -> store (+ Enter jumps to the Institutions page)
# ---------------------------------------------------------------------------
@callback(Output("store-search", "data"), Input("nav-search", "value"))
def sync_search(value):
    return value or ""


@callback(
    Output("url", "pathname"),
    Input("nav-search", "n_submit"),
    State("url", "pathname"),
    prevent_initial_call=True,
)
def jump_to_table(_n_submit, pathname):
    """Pressing Enter in the search box opens the record explorer."""
    return "/institutions" if pathname != "/institutions" else no_update


# ---------------------------------------------------------------------------
# Sidebar: active link highlighting
# ---------------------------------------------------------------------------
@callback(
    Output("nav-overview", "className"),
    Output("nav-geography", "className"),
    Output("nav-analytics", "className"),
    Output("nav-institutions", "className"),
    Input("url", "pathname"),
)
def highlight_nav(pathname):
    def cls(path):
        return "side-link active" if pathname == path else "side-link"
    return cls("/"), cls("/geography"), cls("/analytics"), cls("/institutions")


# ---------------------------------------------------------------------------
# Cross-filter chips (shown under the navbar on every page)
# ---------------------------------------------------------------------------
@callback(
    Output("xf-chip-bar", "children"),
    Output("xf-chip-bar", "className"),
    Input("store-crossfilter", "data"),
)
def render_chips(crossfilter):
    xf = crossfilter or {}
    if not xf:
        return [], "chip-bar"
    chips = [
        html.Button(
            [html.Span(f"{CROSSFILTER_LABELS.get(col, col)}: {val}"),
             html.Span("✕", className="chip-x")],
            id={"type": "xf-chip", "key": col},
            className="chip",
            title="Remove this selection",
        )
        for col, val in xf.items()
    ]
    chips.append(
        html.Button("Clear all", id="btn-clear-xf", className="btn btn-link")
    )
    return chips, "chip-bar visible"


@callback(
    Output("store-crossfilter", "data", allow_duplicate=True),
    Input({"type": "xf-chip", "key": ALL}, "n_clicks"),
    State("store-crossfilter", "data"),
    prevent_initial_call=True,
)
def remove_chip(clicks, crossfilter):
    if not any(clicks):
        return no_update
    key = ctx.triggered_id["key"]
    xf = dict(crossfilter or {})
    xf.pop(key, None)
    return xf


@callback(
    Output("store-crossfilter", "data", allow_duplicate=True),
    Input("btn-clear-xf", "n_clicks"),
    Input("btn-reset-filters", "n_clicks"),
    prevent_initial_call=True,
)
def clear_crossfilter(_clear, _reset):
    """'Clear all' chip and the sidebar Reset both wipe chart selections."""
    return {}


# ---------------------------------------------------------------------------
# Global export: download the currently filtered dataset as CSV
# ---------------------------------------------------------------------------
@callback(
    Output("dl-global", "data"),
    Input("btn-export-global", "n_clicks"),
    State("store-filters", "data"),
    State("store-crossfilter", "data"),
    State("store-search", "data"),
    prevent_initial_call=True,
)
def export_global(_clicks, filters, crossfilter, search):
    d = apply_filters(DF, filters, crossfilter, search=search)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    return dcc.send_data_frame(
        d.to_csv, f"eduatlas_export_{stamp}.csv", index=False)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=8050)
