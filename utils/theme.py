"""
Design tokens + Plotly theming.

One source of truth for colours so the CSS (``assets/styles.css``) and every
figure stay in sync. Two Plotly templates are registered at import time:
``edu_light`` and ``edu_dark`` — figure builders call :func:`template` with the
current value of ``store-theme``.
"""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio

# ---------------------------------------------------------------------------
# Palette (mirrors the CSS custom properties in assets/styles.css)
# ---------------------------------------------------------------------------
PRIMARY = "#0E7C66"        # deep teal-green — nod to the Bangladesh flag
PRIMARY_DARK = "#2FBFA0"   # brighter variant used on dark surfaces
ACCENT = "#E8A33D"         # warm amber for highlights / secondary series

# Colour-blind-aware categorical ramp (teal anchors the brand).
CATEGORICAL = [
    "#0E7C66", "#E8A33D", "#3B7DD8", "#C65A76", "#7A67C9",
    "#4FA3A5", "#8C9A46", "#B0764A", "#5E6E7E",
]

# Sequential ramps for the choropleth / heatmap.
SEQ_LIGHT = ["#E7F4F0", "#B9DFD5", "#8ACAB9", "#57B29C", "#2E9880", "#0E7C66", "#085743"]
SEQ_DARK = ["#12241F", "#164A3D", "#1D6B57", "#279071", "#2FBFA0", "#6FD8C0", "#B5EEDF"]

DIM_OPACITY = 0.32  # opacity for non-selected marks when cross-filtering

_LIGHT = {
    "paper": "rgba(0,0,0,0)",
    "plot": "rgba(0,0,0,0)",
    "ink": "#17242F",
    "muted": "#5B6B7B",
    "grid": "#E3E9EF",
    "hover_bg": "#FFFFFF",
}
_DARK = {
    "paper": "rgba(0,0,0,0)",
    "plot": "rgba(0,0,0,0)",
    "ink": "#E9F0F6",
    "muted": "#93A4B5",
    "grid": "#26333F",
    "hover_bg": "#1B2836",
}

FONT_STACK = "Inter, 'Segoe UI', system-ui, sans-serif"


def _build_template(tokens: dict) -> go.layout.Template:
    return go.layout.Template(
        layout=go.Layout(
            font=dict(family=FONT_STACK, size=12.5, color=tokens["ink"]),
            paper_bgcolor=tokens["paper"],
            plot_bgcolor=tokens["plot"],
            colorway=CATEGORICAL,
            margin=dict(l=8, r=8, t=34, b=8),
            hoverlabel=dict(
                bgcolor=tokens["hover_bg"],
                bordercolor=tokens["grid"],
                font=dict(family=FONT_STACK, size=12, color=tokens["ink"]),
            ),
            hovermode="closest",
            xaxis=dict(
                gridcolor=tokens["grid"], zerolinecolor=tokens["grid"],
                linecolor=tokens["grid"], tickcolor=tokens["grid"],
                title_font=dict(size=12, color=tokens["muted"]),
            ),
            yaxis=dict(
                gridcolor=tokens["grid"], zerolinecolor=tokens["grid"],
                linecolor=tokens["grid"], tickcolor=tokens["grid"],
                title_font=dict(size=12, color=tokens["muted"]),
            ),
            legend=dict(
                orientation="h", yanchor="bottom", y=-0.22, x=0,
                font=dict(size=11.5, color=tokens["muted"]),
                bgcolor="rgba(0,0,0,0)",
            ),
            # Smooth morphs when filters change the data underneath a figure.
            transition=dict(duration=380, easing="cubic-in-out"),
        )
    )


pio.templates["edu_light"] = _build_template(_LIGHT)
pio.templates["edu_dark"] = _build_template(_DARK)


def template(theme: str | None) -> str:
    """Map the theme store value to a registered Plotly template name."""
    return "edu_dark" if theme == "dark" else "edu_light"


def brand_color(theme: str | None) -> str:
    return PRIMARY_DARK if theme == "dark" else PRIMARY


def seq_scale(theme: str | None) -> list[str]:
    return SEQ_DARK if theme == "dark" else SEQ_LIGHT


def muted_color(theme: str | None) -> str:
    return _DARK["muted"] if theme == "dark" else _LIGHT["muted"]


def graph_config(filename: str) -> dict:
    """Shared dcc.Graph config: clean modebar + hi-res PNG download."""
    return {
        "displaylogo": False,
        "modeBarButtonsToRemove": [
            "lasso2d", "select2d", "autoScale2d", "zoomIn2d", "zoomOut2d",
        ],
        "toImageButtonOptions": {
            "format": "png",
            "filename": filename,
            "scale": 2,
        },
        "responsive": True,
    }


def style_fig(fig: go.Figure, theme: str | None, title: str | None = None) -> go.Figure:
    """Apply the theme template plus a consistently styled title."""
    fig.update_layout(template=template(theme))
    if title:
        fig.update_layout(
            title=dict(
                text=title, x=0, xanchor="left",
                font=dict(size=13.5, family=FONT_STACK, weight=600),
                pad=dict(b=6),
            )
        )
    return fig
