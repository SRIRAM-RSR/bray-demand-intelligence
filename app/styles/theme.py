"""Enterprise UI Theme & Plotly Styling for Bray Demand Intelligence."""

from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go


PRIMARY_NAVY = "#0F172A"
CARD_BACKGROUND = "#1E293B"
ACCENT_BLUE = "#60A5FA"
ACCENT_ORANGE = "#F59E0B"
ACCENT_TEAL = "#2DD4BF"
SLATE_MUTED = "#94A3B8"
TEXT_PRIMARY = "#F8FAFC"
BORDER_COLOR = "#334155"
GRID_COLOR = "#334155"


def apply_enterprise_theme() -> None:
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {PRIMARY_NAVY};
            color: {TEXT_PRIMARY};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {PRIMARY_NAVY};
            color: {TEXT_PRIMARY};
        }}
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] .stMarkdown p,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {{
            color: {TEXT_PRIMARY} !important;
        }}
        div[data-testid="stMetric"] {{
            background-color: {CARD_BACKGROUND};
            border: 1px solid {BORDER_COLOR};
            border-radius: 10px;
            padding: 16px 18px;
            margin-bottom: 0.35rem;
            box-shadow: 0 2px 8px rgba(2, 6, 23, 0.18);
        }}
        div[data-testid="stMetricValue"] {{
            color: {TEXT_PRIMARY};
        }}
        div[data-testid="stMetricLabel"],
        div[data-testid="stMetricLabel"] p {{
            color: {SLATE_MUTED};
        }}
        .bray-header {{
            padding: 1rem 1.25rem;
            background: linear-gradient(110deg, {PRIMARY_NAVY} 0%, {CARD_BACKGROUND} 100%);
            color: {TEXT_PRIMARY};
            border: 1px solid {BORDER_COLOR};
            border-radius: 10px;
            margin-bottom: 1.25rem;
        }}
        .bray-header h1 {{
            margin: 0;
            font-size: 1.55rem;
            font-weight: 700;
            letter-spacing: 0.02em;
        }}
        .bray-header p {{
            margin: 0.15rem 0 0 0;
            font-size: 0.85rem;
            color: {SLATE_MUTED};
        }}
        @media (max-width: 640px) {{
            .bray-header {{
                padding: 0.85rem 1rem;
            }}
            .bray-header h1 {{
                font-size: 1.3rem;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_banner(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="bray-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, height: int = 550) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=max(height, 550),
        autosize=True,
        paper_bgcolor=CARD_BACKGROUND,
        plot_bgcolor=CARD_BACKGROUND,
        margin=dict(l=65, r=28, t=90, b=65),
        font=dict(family="Inter, Segoe UI, sans-serif", size=13, color=TEXT_PRIMARY),
        title_font=dict(size=18, color=TEXT_PRIMARY),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=12, color=TEXT_PRIMARY),
            bgcolor="rgba(30, 41, 59, 0.9)",
            bordercolor=BORDER_COLOR,
            borderwidth=1,
        ),
        xaxis=dict(
            gridcolor=GRID_COLOR,
            linecolor=BORDER_COLOR,
            zerolinecolor=GRID_COLOR,
            tickfont=dict(size=13, color=SLATE_MUTED),
            title_font=dict(size=16, color=TEXT_PRIMARY),
        ),
        yaxis=dict(
            gridcolor=GRID_COLOR,
            linecolor=BORDER_COLOR,
            zerolinecolor=GRID_COLOR,
            tickfont=dict(size=13, color=SLATE_MUTED),
            title_font=dict(size=16, color=TEXT_PRIMARY),
        ),
    )
    return fig
