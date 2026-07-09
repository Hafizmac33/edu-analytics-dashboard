"""
Top navigation bar.

Contains the brand block, the global search box (drives ``store-search``),
the filtered-CSV export button and the light/dark toggle. The burger button
only shows on small screens and slides the sidebar in/out (see assets/app.js).
"""

from dash import dcc, html

from components.icons import icon


def navbar() -> html.Header:
    return html.Header(
        className="navbar",
        children=[
            html.Button(
                icon("menu"), id="btn-sidebar-toggle",
                className="icon-btn nav-burger", title="Menu",
                **{"aria-label": "Toggle navigation"},
            ),
            html.Div(
                className="brand",
                children=[
                    html.Div("EA", className="brand-mark"),
                    html.Div(
                        [
                            html.Div("EduAtlas", className="brand-name"),
                            html.Div(
                                "Bangladesh Education Analytics",
                                className="brand-sub",
                            ),
                        ]
                    ),
                ],
            ),
            html.Div(
                className="nav-search",
                children=[
                    icon("search", 16, "nav-search-icon"),
                    dcc.Input(
                        id="nav-search",
                        type="search",
                        placeholder="Search name, EIIN, address, upazila…",
                        debounce=True,
                        autoComplete="off",
                    ),
                ],
            ),
            html.Div(
                className="nav-actions",
                children=[
                    html.Button(
                        [icon("download", 16), html.Span("Export CSV")],
                        id="btn-export-global",
                        className="btn btn-ghost",
                        title="Download the currently filtered dataset",
                    ),
                    html.Button(
                        [icon("sun", 17, "icon-sun"), icon("moon", 17, "icon-moon")],
                        id="btn-theme",
                        className="icon-btn theme-toggle",
                        title="Toggle light / dark mode",
                        **{"aria-label": "Toggle colour theme"},
                    ),
                ],
            ),
        ],
    )
