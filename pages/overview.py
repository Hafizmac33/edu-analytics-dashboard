"""
Overview page — the landing view.

* Six KPI cards summarising the filtered dataset.
* Four cross-filterable charts (click a bar/slice to filter every other
  visual; click it again to clear).
* Drill-down: selecting an institute type reveals its level breakdown.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, callback, ctx, dcc, html, register_page

from components.kpi_cards import kpi_card, kpi_row
from utils.data_loader import load_data
from utils.filters import apply_filters, toggle_crossfilter
from utils.theme import (
    ACCENT, CATEGORICAL, DIM_OPACITY, brand_color, graph_config, muted_color,
    style_fig,
)

register_page(__name__, path="/", name="Overview", title="EduAtlas · Overview")

DF = load_data()


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def layout(**_kwargs):
    return html.Div(
        className="page",
        children=[
            html.Div(
                className="page-head",
                children=[
                    html.H2("Overview"),
                    html.P(
                        "National snapshot of registered education institutes. "
                        "Click any bar or slice to cross-filter the page.",
                        className="page-caption",
                    ),
                ],
            ),
            kpi_row(
                [
                    kpi_card("kpi-total", "Institutes", "school", color_idx=0),
                    kpi_card("kpi-districts", "Districts covered", "pin", color_idx=2),
                    kpi_card("kpi-upazilas", "Upazilas / thanas", "grid", color_idx=4),
                    kpi_card("kpi-mpo", "MPO enlisted", "badge", color_idx=1),
                    kpi_card("kpi-coed", "Co-education", "users", color_idx=3),
                    kpi_card("kpi-public", "Public managed", "building", color_idx=5),
                ]
            ),
            html.Div(
                className="charts-grid",
                children=[
                    html.Div(
                        className="card span-7",
                        children=[
                            dcc.Graph(
                                id="ov-fig-type",
                                config=graph_config("institutes_by_type"),
                                className="graph",
                                style={"height": "360px"},
                            )
                        ],
                    ),
                    html.Div(
                        className="card span-5",
                        children=[
                            dcc.Graph(
                                id="ov-fig-district",
                                config=graph_config("top_districts"),
                                className="graph",
                                style={"height": "360px"},
                            )
                        ],
                    ),
                    # Drill-down panel: appears when an institute type is selected.
                    html.Div(
                        id="ov-drill-card",
                        className="card span-12 drill-card",
                        style={"display": "none"},
                        children=[
                            dcc.Graph(
                                id="ov-fig-level",
                                config=graph_config("levels_breakdown"),
                                className="graph",
                                style={"height": "300px"},
                            )
                        ],
                    ),
                    html.Div(
                        className="card span-4",
                        children=[
                            dcc.Graph(
                                id="ov-fig-mgmt",
                                config=graph_config("management_mix"),
                                className="graph",
                                style={"height": "300px"},
                            )
                        ],
                    ),
                    html.Div(
                        className="card span-4",
                        children=[
                            dcc.Graph(
                                id="ov-fig-mpo",
                                config=graph_config("mpo_status"),
                                className="graph",
                                style={"height": "300px"},
                            )
                        ],
                    ),
                    html.Div(
                        className="card span-4",
                        children=[
                            dcc.Graph(
                                id="ov-fig-study",
                                config=graph_config("study_type"),
                                className="graph",
                                style={"height": "300px"},
                            )
                        ],
                    ),
                ],
            ),
        ],
    )


# ---------------------------------------------------------------------------
# Figure builders (pure functions: data in, styled figure out)
# ---------------------------------------------------------------------------
def _bar_by_type(df: pd.DataFrame, selected: str | None, theme: str) -> go.Figure:
    counts = df["type"].value_counts().loc[lambda s: s > 0].sort_values()
    opac = [1.0 if (selected is None or t == selected) else DIM_OPACITY
            for t in counts.index]
    fig = go.Figure(
        go.Bar(
            x=counts.values,
            y=counts.index.tolist(),
            orientation="h",
            marker=dict(color=brand_color(theme), opacity=opac),
            text=[f"{v:,}" for v in counts.values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x:,} institutes<extra></extra>",
        )
    )
    fig.update_xaxes(showgrid=True, title=None)
    fig.update_yaxes(showgrid=False, title=None)
    title = "Institutes by type"
    if selected:
        title += "  ·  click again to clear"
    return style_fig(fig, theme, title)


def _bar_top_districts(df: pd.DataFrame, selected: str | None, theme: str) -> go.Figure:
    counts = df["district"].value_counts().loc[lambda s: s > 0].head(10).sort_values()
    opac = [1.0 if (selected is None or d == selected) else DIM_OPACITY
            for d in counts.index]
    fig = go.Figure(
        go.Bar(
            x=counts.values,
            y=counts.index.tolist(),
            orientation="h",
            marker=dict(color=ACCENT, opacity=opac),
            text=[f"{v:,}" for v in counts.values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x:,} institutes<extra></extra>",
        )
    )
    fig.update_xaxes(showgrid=True, title=None)
    fig.update_yaxes(showgrid=False, title=None)
    return style_fig(fig, theme, "Top 10 districts")


def _donut(df: pd.DataFrame, column: str, title: str, selected: str | None,
           theme: str) -> go.Figure:
    counts = df[column].value_counts().loc[lambda s: s > 0]
    base = CATEGORICAL[: len(counts)]
    colors, pulls = [], []
    for label, color in zip(counts.index, base):
        dim = selected is not None and label != selected
        colors.append(_with_alpha(color, DIM_OPACITY) if dim else color)
        pulls.append(0.06 if (selected is not None and label == selected) else 0)
    fig = go.Figure(
        go.Pie(
            labels=counts.index.tolist(),
            values=counts.values,
            hole=0.62,
            marker=dict(colors=colors, line=dict(width=0)),
            pull=pulls,
            textinfo="percent",
            textfont=dict(size=11.5),
            hovertemplate="<b>%{label}</b><br>%{value:,} institutes "
                          "(%{percent})<extra></extra>",
            sort=True,
        )
    )
    total = int(counts.sum())
    fig.add_annotation(
        text=f"<b>{total:,}</b><br><span style='font-size:11px'>total</span>",
        showarrow=False, font=dict(size=15, color=muted_color(theme)),
    )
    return style_fig(fig, theme, title)


def _bar_levels(df: pd.DataFrame, inst_type: str, theme: str) -> go.Figure:
    sub = df[df["type"] == inst_type]
    counts = sub["level"].value_counts().loc[lambda s: s > 0].head(12).sort_values()
    fig = go.Figure(
        go.Bar(
            x=counts.values,
            y=counts.index.tolist(),
            orientation="h",
            marker=dict(color=brand_color(theme)),
            text=[f"{v:,}" for v in counts.values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>%{x:,} institutes<extra></extra>",
        )
    )
    fig.update_xaxes(showgrid=True, title=None)
    fig.update_yaxes(showgrid=False, title=None)
    return style_fig(fig, theme, f"Drill-down · levels within “{inst_type}”")


def _with_alpha(hex_color: str, alpha: float) -> str:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
@callback(
    Output("kpi-total", "children"),
    Output("kpi-districts", "children"),
    Output("kpi-upazilas", "children"),
    Output("kpi-mpo", "children"),
    Output("kpi-coed", "children"),
    Output("kpi-public", "children"),
    Input("store-filters", "data"),
    Input("store-crossfilter", "data"),
)
def update_kpis(filters, crossfilter):
    d = apply_filters(DF, filters, crossfilter)
    n = len(d)
    pct = lambda part: f"{(part / n * 100):.1f}%" if n else "0%"  # noqa: E731
    mpo = int((d["mpo"] == "Yes").sum())
    coed = int(d["study_type"].astype("string").str.startswith("Co-").sum())
    public = int((d["management"] == "Public").sum())
    return (
        f"{n:,}",
        f"{d['district'].nunique():,}",
        f"{d['upazila'].nunique():,}",
        pct(mpo),
        pct(coed),
        pct(public),
    )


@callback(
    Output("ov-fig-type", "figure"),
    Output("ov-fig-district", "figure"),
    Output("ov-fig-mgmt", "figure"),
    Output("ov-fig-mpo", "figure"),
    Output("ov-fig-study", "figure"),
    Output("ov-fig-level", "figure"),
    Output("ov-drill-card", "style"),
    Input("store-filters", "data"),
    Input("store-crossfilter", "data"),
    Input("store-theme", "data"),
)
def update_figures(filters, crossfilter, theme):
    xf = crossfilter or {}

    # Each "owner" chart excludes its own key -> highlight instead of vanish.
    fig_type = _bar_by_type(
        apply_filters(DF, filters, xf, exclude="type"), xf.get("type"), theme)
    fig_district = _bar_top_districts(
        apply_filters(DF, filters, xf, exclude="district"), xf.get("district"), theme)
    fig_mgmt = _donut(
        apply_filters(DF, filters, xf, exclude="management"),
        "management", "Management mix", xf.get("management"), theme)
    fig_mpo = _donut(
        apply_filters(DF, filters, xf, exclude="mpo"),
        "mpo", "MPO enlisted", xf.get("mpo"), theme)
    fig_study = _donut(
        apply_filters(DF, filters, xf, exclude="study_type"),
        "study_type", "Study type", xf.get("study_type"), theme)

    # Drill-down: level composition of the selected type.
    if xf.get("type"):
        drill = _bar_levels(apply_filters(DF, filters, xf, exclude="level"),
                            xf["type"], theme)
        drill_style = {"display": "block"}
    else:
        drill = go.Figure()
        drill_style = {"display": "none"}

    return fig_type, fig_district, fig_mgmt, fig_mpo, fig_study, drill, drill_style


@callback(
    Output("store-crossfilter", "data", allow_duplicate=True),
    Input("ov-fig-type", "clickData"),
    Input("ov-fig-district", "clickData"),
    Input("ov-fig-mgmt", "clickData"),
    Input("ov-fig-mpo", "clickData"),
    Input("ov-fig-study", "clickData"),
    State("store-crossfilter", "data"),
    prevent_initial_call=True,
)
def on_chart_click(c_type, c_district, c_mgmt, c_mpo, c_study, crossfilter):
    """Route a click on any overview chart into the shared cross-filter."""
    source = ctx.triggered_id
    payload = {
        "ov-fig-type": ("type", c_type, "y"),
        "ov-fig-district": ("district", c_district, "y"),
        "ov-fig-mgmt": ("management", c_mgmt, "label"),
        "ov-fig-mpo": ("mpo", c_mpo, "label"),
        "ov-fig-study": ("study_type", c_study, "label"),
    }.get(source)
    if not payload or not payload[1]:
        return crossfilter or {}
    column, click, key = payload
    value = click["points"][0].get(key)
    return toggle_crossfilter(crossfilter, column, value)
