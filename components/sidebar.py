"""
Sidebar = page navigation + the global filter panel.

Every dropdown writes into ``store-filters`` through one callback, and every
page reads that store — so filters follow the user across pages, exactly like
a Power BI report-level filter pane.
"""

from dash import Input, Output, callback, dcc, html

from components.icons import icon
from utils.data_loader import load_data
from utils.filters import SIDEBAR_FILTERS, dropdown_options

NAV_ITEMS = [
    ("/", "Overview", "home"),
    ("/geography", "Geography", "map"),
    ("/analytics", "Analytics", "chart"),
    ("/institutions", "Institutions", "table"),
]


def _filter_dropdown(key: str, column: str, label: str, df) -> html.Div:
    return html.Div(
        className="filter-block",
        children=[
            html.Label(label, htmlFor=f"flt-{key}"),
            dcc.Dropdown(
                id=f"flt-{key}",
                options=dropdown_options(df, column),
                multi=True,
                placeholder="All",
                className="filter-dd",
            ),
        ],
    )


def sidebar() -> html.Aside:
    df = load_data()
    return html.Aside(
        id="sidebar",
        className="sidebar",
        children=[
            html.Nav(
                className="side-nav",
                children=[
                    dcc.Link(
                        [icon(icn, 17), html.Span(name)],
                        href=path,
                        id=f"nav-{name.lower()}",
                        className="side-link",
                    )
                    for path, name, icn in NAV_ITEMS
                ],
            ),
            html.Div(
                className="filter-head",
                children=[
                    icon("filter", 15),
                    html.Span("Filters"),
                    html.Button(
                        [icon("reset", 14), html.Span("Reset")],
                        id="btn-reset-filters",
                        className="btn btn-link",
                        title="Clear all filters and selections",
                    ),
                ],
            ),
            html.Div(
                className="filter-list",
                children=[
                    _filter_dropdown(key, col, label, df)
                    for key, (col, label) in SIDEBAR_FILTERS.items()
                ],
            ),
            html.Div(
                className="sidebar-foot",
                children=[
                    html.Span(f"{len(df):,} institutes"),
                    html.Span("Source: EIIN registry"),
                ],
            ),
        ],
    )


# --------------------------------------------------------------------------
# Callbacks
# --------------------------------------------------------------------------
@callback(
    Output("store-filters", "data"),
    [Input(f"flt-{key}", "value") for key in SIDEBAR_FILTERS],
)
def collect_filters(*values):
    """Bundle every sidebar dropdown into one dict for the pages to consume."""
    return {key: vals for key, vals in zip(SIDEBAR_FILTERS, values) if vals}


@callback(
    [Output(f"flt-{key}", "value") for key in SIDEBAR_FILTERS],
    Input("btn-reset-filters", "n_clicks"),
    prevent_initial_call=True,
)
def reset_filters(_clicks):
    """Reset button clears every dropdown (crossfilter is cleared in app.py)."""
    return [None] * len(SIDEBAR_FILTERS)
