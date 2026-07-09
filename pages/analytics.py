"""
Analytics page — composition and hierarchy views.

* Treemap: Division → District (native click-to-drill).
* Sunburst: Institute type → level (levels beyond the top 8 per type are
  grouped as "Other" to keep the ring readable).
* Heatmap: area class × institute type.
* Grouped bar: study type by management.

These visuals respect the sidebar filters and any active cross-filter chips.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html, register_page

from utils.data_loader import load_data
from utils.filters import apply_filters
from utils.theme import (
    CATEGORICAL, graph_config, muted_color, seq_scale, style_fig, template,
)

register_page(__name__, path="/analytics", name="Analytics",
              title="EduAtlas · Analytics")

DF = load_data()

TOP_LEVELS_PER_TYPE = 8


def layout(**_kwargs):
    return html.Div(
        className="page",
        children=[
            html.Div(
                className="page-head",
                children=[
                    html.H2("Analytics"),
                    html.P(
                        "Composition of the system. Click treemap or sunburst "
                        "segments to drill in; click the centre to zoom out.",
                        className="page-caption",
                    ),
                ],
            ),
            html.Div(
                className="charts-grid",
                children=[
                    html.Div(
                        className="card span-6",
                        children=[dcc.Graph(
                            id="an-fig-treemap",
                            config=graph_config("division_district_treemap"),
                            className="graph", style={"height": "420px"},
                        )],
                    ),
                    html.Div(
                        className="card span-6",
                        children=[dcc.Graph(
                            id="an-fig-sunburst",
                            config=graph_config("type_level_sunburst"),
                            className="graph", style={"height": "420px"},
                        )],
                    ),
                    html.Div(
                        className="card span-7",
                        children=[dcc.Graph(
                            id="an-fig-heatmap",
                            config=graph_config("area_type_heatmap"),
                            className="graph", style={"height": "360px"},
                        )],
                    ),
                    html.Div(
                        className="card span-5",
                        children=[dcc.Graph(
                            id="an-fig-study-mgmt",
                            config=graph_config("study_by_management"),
                            className="graph", style={"height": "360px"},
                        )],
                    ),
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Figure builders
# ---------------------------------------------------------------------------
def _as_str(frame: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Plotly Express hierarchy charts choke on pandas Categoricals
    (non-ordered ``max`` in px internals) — hand over plain strings."""
    frame = frame.copy()
    for col in cols:
        frame[col] = frame[col].astype("string")
    return frame


def _treemap(df: pd.DataFrame, theme: str) -> go.Figure:
    grp = (df.groupby(["division", "district"], observed=True)
             .size().rename("count").reset_index())
    grp = _as_str(grp, ["division", "district"])
    fig = px.treemap(
        grp, path=["division", "district"], values="count",
        color="division", color_discrete_sequence=CATEGORICAL,
    )
    fig.update_traces(
        marker=dict(cornerradius=4),
        hovertemplate="<b>%{label}</b><br>%{value:,} institutes<extra></extra>",
        textinfo="label+value",
        tiling=dict(pad=2),
    )
    fig.update_layout(margin=dict(l=4, r=4, t=40, b=4))
    return style_fig(fig, theme, "Institutes by division › district (click to drill)")


def _sunburst(df: pd.DataFrame, theme: str) -> go.Figure:
    # Keep the ring legible: top N levels per type, remainder lumped as Other.
    grp = (df.groupby(["type", "level"], observed=True)
             .size().rename("count").reset_index())
    grp["rank"] = grp.groupby("type", observed=True)["count"] \
                     .rank(ascending=False, method="first")
    grp["level"] = grp["level"].astype("string") \
        .where(grp["rank"] <= TOP_LEVELS_PER_TYPE, "Other")
    grp = (grp.groupby(["type", "level"], observed=True)["count"]
              .sum().reset_index())
    grp = _as_str(grp, ["type", "level"])
    fig = px.sunburst(
        grp, path=["type", "level"], values="count",
        color="type", color_discrete_sequence=CATEGORICAL,
    )
    fig.update_traces(
        insidetextorientation="radial",
        hovertemplate="<b>%{label}</b><br>%{value:,} institutes<extra></extra>",
    )
    fig.update_layout(margin=dict(l=4, r=4, t=40, b=4))
    return style_fig(fig, theme, "Type › level composition (click to drill)")


def _heatmap(df: pd.DataFrame, theme: str) -> go.Figure:
    pivot = pd.crosstab(df["area"], df["type"])
    pivot = pivot.loc[pivot.sum(axis=1) > 0, pivot.sum(axis=0) > 0]
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            colorscale=seq_scale(theme),
            text=pivot.values,
            texttemplate="%{text:,}",
            textfont=dict(size=10.5),
            hovertemplate="<b>%{y}</b> × <b>%{x}</b><br>"
                          "%{z:,} institutes<extra></extra>",
            colorbar=dict(thickness=10, outlinewidth=0,
                          tickfont=dict(size=10, color=muted_color(theme))),
            hoverongaps=False,
        )
    )
    fig.update_xaxes(tickangle=-28, tickfont=dict(size=10.5))
    fig.update_yaxes(tickfont=dict(size=10.5))
    fig.update_layout(margin=dict(l=8, r=8, t=40, b=8))
    return style_fig(fig, theme, "Area class × institute type")


def _study_by_mgmt(df: pd.DataFrame, theme: str) -> go.Figure:
    grp = (df.groupby(["study_type", "management"], observed=True)
             .size().rename("count").reset_index())
    grp = _as_str(grp, ["study_type", "management"])
    fig = px.bar(
        grp, x="study_type", y="count", color="management",
        barmode="group", color_discrete_sequence=CATEGORICAL,
        template=template(theme),
    )
    fig.update_traces(
        hovertemplate="<b>%{x}</b><br>%{fullData.name}: "
                      "%{y:,} institutes<extra></extra>",
    )
    fig.update_xaxes(title=None, tickangle=-15)
    fig.update_yaxes(title=None)
    fig.update_layout(legend_title=None, bargroupgap=0.08)
    return style_fig(fig, theme, "Study type by management")


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
@callback(
    Output("an-fig-treemap", "figure"),
    Output("an-fig-sunburst", "figure"),
    Output("an-fig-heatmap", "figure"),
    Output("an-fig-study-mgmt", "figure"),
    Input("store-filters", "data"),
    Input("store-crossfilter", "data"),
    Input("store-theme", "data"),
)
def update_analytics(filters, crossfilter, theme):
    d = apply_filters(DF, filters, crossfilter)
    return (
        _treemap(d, theme),
        _sunburst(d, theme),
        _heatmap(d, theme),
        _study_by_mgmt(d, theme),
    )
