"""
Geography page — the geovisualization view.

* District choropleth of Bangladesh (bundled, pre-simplified GeoJSON — no
  tile server or token required).
* Metric switcher: total institutes, MPO coverage % or public share %.
* Drill-down: click a district to zoom the context panel into its upazilas
  and type mix; click again (or use the chip) to return to national view.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html, register_page

from utils.data_loader import load_data
from utils.filters import apply_filters, toggle_crossfilter
from utils.geo import load_geojson
from utils.theme import (
    ACCENT, brand_color, graph_config, muted_color, seq_scale, style_fig,
)

register_page(__name__, path="/geography", name="Geography",
              title="EduAtlas · Geography")

DF = load_data()
GEOJSON = load_geojson()

METRICS = {
    "count": "Total institutes",
    "mpo_pct": "MPO coverage %",
    "public_pct": "Public share %",
}


def layout(**_kwargs):
    return html.Div(
        className="page",
        children=[
            html.Div(
                className="page-head",
                children=[
                    html.H2("Geography"),
                    html.P(
                        "Where institutes are on the map. Click a district to "
                        "drill into its upazilas; click it again to zoom back out.",
                        className="page-caption",
                    ),
                ],
            ),
            html.Div(
                className="charts-grid",
                children=[
                    html.Div(
                        className="card span-7 map-card",
                        children=[
                            html.Div(
                                className="card-toolbar",
                                children=[
                                    html.Div(id="geo-breadcrumb",
                                             className="breadcrumb"),
                                    dcc.Dropdown(
                                        id="geo-metric",
                                        options=[{"label": v, "value": k}
                                                 for k, v in METRICS.items()],
                                        value="count",
                                        clearable=False,
                                        className="metric-dd",
                                    ),
                                ],
                            ),
                            dcc.Graph(
                                id="geo-map",
                                config=graph_config("bd_district_map"),
                                className="graph",
                                style={"height": "560px"},
                            ),
                        ],
                    ),
                    html.Div(
                        className="span-5 geo-side",
                        children=[
                            html.Div(
                                className="card",
                                children=[
                                    dcc.Graph(
                                        id="geo-fig-upazila",
                                        config=graph_config("upazila_breakdown"),
                                        className="graph",
                                        style={"height": "330px"},
                                    )
                                ],
                            ),
                            html.Div(
                                className="card",
                                children=[
                                    dcc.Graph(
                                        id="geo-fig-typesplit",
                                        config=graph_config("type_split"),
                                        className="graph",
                                        style={"height": "206px"},
                                    )
                                ],
                            ),
                        ],
                    ),
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Figure builders
# ---------------------------------------------------------------------------
def _metric_by_district(df: pd.DataFrame, metric: str) -> tuple[pd.DataFrame, str]:
    """Aggregate the chosen metric per district. Returns (frame, suffix)."""
    by_district = df.groupby("district", observed=False)
    out = by_district.size().rename("count").reset_index()

    if metric in ("mpo_pct", "public_pct"):
        flag = (df["mpo"] == "Yes") if metric == "mpo_pct" \
            else (df["management"] == "Public")
        pct = flag.groupby(df["district"], observed=False).mean() * 100
        out["value"] = out["district"].map(pct).fillna(0).round(1)
        return out, "%"

    out["value"] = out["count"]
    return out, ""


def _choropleth(df: pd.DataFrame, metric: str, selected: str | None,
                theme: str) -> go.Figure:
    data, suffix = _metric_by_district(df, metric)
    line_w = [2.4 if d == selected else 0.6 for d in data["district"]]
    line_c = [ACCENT if d == selected else
              ("#0D141B" if theme == "dark" else "#FFFFFF")
              for d in data["district"]]
    fig = go.Figure(
        go.Choropleth(
            geojson=GEOJSON,
            featureidkey="properties.district",
            locations=data["district"],
            z=data["value"],
            colorscale=seq_scale(theme),
            marker=dict(line=dict(width=line_w, color=line_c)),
            customdata=data[["count"]],
            hovertemplate=(
                "<b>%{location}</b><br>"
                + METRICS[metric] + ": %{z:,}" + suffix
                + "<br>Institutes: %{customdata[0]:,}<extra></extra>"
            ),
            colorbar=dict(
                thickness=10, len=0.6, x=0.02, y=0.28,
                tickfont=dict(size=10, color=muted_color(theme)),
                outlinewidth=0,
            ),
        )
    )
    fig.update_geos(
        fitbounds="locations", visible=False,
        bgcolor="rgba(0,0,0,0)", projection_type="mercator",
    )
    fig.update_layout(margin=dict(l=0, r=0, t=34, b=0), uirevision="bd-map")
    return style_fig(fig, theme, METRICS[metric] + " by district")


def _bar_upazila(df: pd.DataFrame, district: str | None, theme: str) -> go.Figure:
    if district:
        sub = df[df["district"] == district]
        counts = (sub["upazila"].value_counts()
                  .loc[lambda s: s > 0].head(12).sort_values())
        title = f"Upazilas in {district} · top {len(counts)}"
        color = ACCENT
    else:
        counts = (df["division"].value_counts()
                  .loc[lambda s: s > 0].sort_values())
        title = "Institutes by division · click the map to drill down"
        color = brand_color(theme)
    fig = go.Figure(
        go.Bar(
            x=counts.values,
            y=counts.index.tolist(),
            orientation="h",
            marker=dict(color=color),
            text=[f"{v:,}" for v in counts.values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x:,} institutes<extra></extra>",
        )
    )
    fig.update_xaxes(showgrid=True, title=None)
    fig.update_yaxes(showgrid=False, title=None)
    return style_fig(fig, theme, title)


def _bar_typesplit(df: pd.DataFrame, district: str | None, theme: str) -> go.Figure:
    scope = df[df["district"] == district] if district else df
    counts = (scope["type"].value_counts()
              .loc[lambda s: s > 0].head(6).sort_values())
    fig = go.Figure(
        go.Bar(
            x=counts.values,
            y=counts.index.tolist(),
            orientation="h",
            marker=dict(color=brand_color(theme), opacity=0.85),
            text=[f"{v:,}" for v in counts.values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x:,} institutes<extra></extra>",
        )
    )
    fig.update_xaxes(showgrid=True, title=None)
    fig.update_yaxes(showgrid=False, title=None)
    where = district or "Bangladesh"
    return style_fig(fig, theme, f"Type mix · {where}")


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
@callback(
    Output("geo-map", "figure"),
    Output("geo-fig-upazila", "figure"),
    Output("geo-fig-typesplit", "figure"),
    Output("geo-breadcrumb", "children"),
    Input("store-filters", "data"),
    Input("store-crossfilter", "data"),
    Input("store-theme", "data"),
    Input("geo-metric", "value"),
)
def update_geo(filters, crossfilter, theme, metric):
    xf = crossfilter or {}
    selected = xf.get("district")

    map_df = apply_filters(DF, filters, xf, exclude="district")
    side_df = apply_filters(DF, filters, xf, exclude="district")

    fig_map = _choropleth(map_df, metric or "count", selected, theme)
    fig_upz = _bar_upazila(side_df, selected, theme)
    fig_split = _bar_typesplit(side_df, selected, theme)

    crumb = [html.Span("Bangladesh", className="crumb-root")]
    if selected:
        crumb += [html.Span("›", className="crumb-sep"),
                  html.Span(selected, className="crumb-leaf")]
    return fig_map, fig_upz, fig_split, crumb


@callback(
    Output("store-crossfilter", "data", allow_duplicate=True),
    Input("geo-map", "clickData"),
    State("store-crossfilter", "data"),
    prevent_initial_call=True,
)
def on_map_click(click, crossfilter):
    if not click:
        return crossfilter or {}
    district = click["points"][0].get("location")
    return toggle_crossfilter(crossfilter, "district", district)
