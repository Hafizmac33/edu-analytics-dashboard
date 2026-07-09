"""
KPI card factory.

Each card renders an icon chip, a big value (updated by callbacks via the
``value_id``) and a caption. The coloured left border is the dashboard's
visual signature — pass a palette index to vary it per card.
"""

from dash import html

from components.icons import icon
from utils.theme import CATEGORICAL


def kpi_card(value_id: str, label: str, icon_name: str, sub_id: str | None = None,
             color_idx: int = 0) -> html.Div:
    color = CATEGORICAL[color_idx % len(CATEGORICAL)]
    children = [
        html.Div(icon(icon_name, 20), className="kpi-icon",
                 style={"color": color, "background": f"{color}1f"}),
        html.Div(
            className="kpi-body",
            children=[
                html.Div("–", id=value_id, className="kpi-value"),
                html.Div(label, className="kpi-label"),
            ],
        ),
    ]
    if sub_id:
        children.append(html.Div("", id=sub_id, className="kpi-sub"))
    return html.Div(
        children,
        className="kpi-card card",
        style={"borderLeft": f"3px solid {color}"},
    )


def kpi_row(cards: list[html.Div]) -> html.Div:
    return html.Div(cards, className="kpi-row")
