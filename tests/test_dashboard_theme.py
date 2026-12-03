from __future__ import annotations

import plotly.graph_objects as go

from app.styles.theme import CARD_BACKGROUND, GRID_COLOR, TEXT_PRIMARY, style_plotly


def test_plotly_style_uses_enterprise_dark_palette_and_minimum_height():
    fig = style_plotly(go.Figure(), height=320)

    assert fig.layout.paper_bgcolor == CARD_BACKGROUND
    assert fig.layout.plot_bgcolor == CARD_BACKGROUND
    assert fig.layout.font.color == TEXT_PRIMARY
    assert fig.layout.xaxis.gridcolor == GRID_COLOR
    assert fig.layout.yaxis.gridcolor == GRID_COLOR
    assert fig.layout.xaxis.title.font.size == 16
    assert fig.layout.yaxis.title.font.size == 16
    assert fig.layout.height >= 550


def test_plotly_style_preserves_requested_taller_charts():
    fig = style_plotly(go.Figure(), height=700)

    assert fig.layout.height == 700
