"""
Tiny inline-SVG icon set (stroke style, inherits ``currentColor``).

Dash 4 removed the ``html.Svg`` family, so icons are injected as raw markup
through ``dcc.Markdown(dangerously_allow_html=True)`` — the strings below are
static and app-authored, so this is safe. Inline SVG keeps icons themeable
via CSS ``currentColor`` with no icon-font dependency.
"""

from dash import dcc, html

_ATTRS = ('xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
          'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
          'stroke-linejoin="round"')

_PATHS = {
    # navigation ------------------------------------------------------------
    "home": ["M3 10.5 12 3l9 7.5", "M5 9.5V21h14V9.5", "M9.5 21v-6h5v6"],
    "map": ["M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Z", "M9 4v14", "M15 6v14"],
    "chart": ["M4 20V6", "M4 20h16", "M8.5 16v-5", "M13 16V8", "M17.5 16v-8"],
    "table": ["M4 5h16v14H4z", "M4 10h16", "M4 15h16", "M10 5v14"],
    # actions ---------------------------------------------------------------
    "search": ["M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14Z", "m20 20-3.8-3.8"],
    "download": ["M12 4v10", "m7.5 10.5 4.5 4 4.5-4", "M4.5 19.5h15"],
    "sun": ["M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10Z", "M12 2v2", "M12 20v2",
            "m4.9 4.9 1.4 1.4", "m17.7 17.7 1.4 1.4", "M2 12h2", "M20 12h2",
            "m4.9 19.1 1.4-1.4", "m17.7 6.3 1.4-1.4"],
    "moon": ["M20 13.5A8 8 0 1 1 10.5 4 6.5 6.5 0 0 0 20 13.5Z"],
    "menu": ["M4 6.5h16", "M4 12h16", "M4 17.5h16"],
    "x": ["m6 6 12 12", "m18 6-12 12"],
    "reset": ["M3.5 8A9 9 0 0 1 20 10", "M3.5 3.5V8H8",
              "M20.5 16a9 9 0 0 1-16.5-2", "M20.5 20.5V16H16"],
    "filter": ["M4 5h16l-6.5 7.5V19l-3 1.5v-8L4 5Z"],
    # KPI cards ---------------------------------------------------------------
    "school": ["M12 3 2 8l10 5 10-5-10-5Z", "M6 10.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-5.5",
               "M22 8v5"],
    "pin": ["M12 21s-7-6.1-7-11a7 7 0 1 1 14 0c0 4.9-7 11-7 11Z",
            "M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z"],
    "grid": ["M4 4h7v7H4z", "M13 4h7v7h-7z", "M4 13h7v7H4z", "M13 13h7v7h-7z"],
    "badge": ["m12 2 2.4 2.4 3.4-.5.6 3.3 3 1.6-1.5 3 1.5 3-3 1.6-.6 3.3-3.4-.5L12 22l-2.4-2.8-3.4.5-.6-3.3-3-1.6 1.5-3-1.5-3 3-1.6.6-3.3 3.4.5L12 2Z",
              "m8.8 12 2.2 2.2 4.2-4.4"],
    "users": ["M8.5 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z",
              "M2.5 20c0-3 2.7-5 6-5s6 2 6 5",
              "M15.5 11a3.2 3.2 0 1 0-2.3-5.4", "M16 15c2.8.3 5.5 2.1 5.5 5"],
    "building": ["M5 21V5a1 1 0 0 1 1-1h8a1 1 0 0 1 1 1v16", "M15 9h4v12",
                 "M3 21h18", "M8.5 8h1", "M11.5 8h1", "M8.5 12h1", "M11.5 12h1",
                 "M8.5 16h1", "M11.5 16h1"],
}


def icon(name: str, size: int = 18, class_name: str = "") -> html.Div:
    """Return an inline SVG icon wrapped for flexbox alignment."""
    paths = "".join(f'<path d="{d}"/>' for d in _PATHS[name])
    svg = f'<svg width="{size}" height="{size}" {_ATTRS}>{paths}</svg>'
    return html.Div(
        dcc.Markdown(svg, dangerously_allow_html=True),
        className=f"icon {class_name}".strip(),
    )
