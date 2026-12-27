"""Custom institutional CSS and cohesive Plotly theme helper."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from config import CHART_PALETTE, COLORS


def inject_custom_css() -> None:
    """Inject modern navy blue, white, and light blue institutional styling."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
            color: {COLORS['text']};
        }}

        .stApp {{
            background-color: {COLORS['ice_soft']};
        }}

        .block-container {{
            padding-top: 1.4rem;
            padding-bottom: 2.5rem;
            max-width: 1380px;
        }}

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, {COLORS['navy']} 0%, {COLORS['navy_mid']} 100%);
            border-right: 1px solid rgba(255,255,255,0.08);
        }}
        section[data-testid="stSidebar"] * {{
            color: #E8F0FA !important;
        }}
        section[data-testid="stSidebar"] .stRadio > div {{
            gap: 0.25rem;
        }}
        section[data-testid="stSidebar"] .stRadio label {{
            padding: 0.45rem 0.7rem;
            border-radius: 8px;
            transition: background 0.15s ease;
            font-size: 0.90rem;
            font-weight: 500;
            border: 1px solid transparent;
        }}
        section[data-testid="stSidebar"] .stRadio label:hover {{
            background: rgba(255,255,255,0.10);
        }}
        section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] hr {{
            border-color: rgba(255,255,255,0.14);
        }}

        /* Hero Header Banner */
        .cp-hero {{
            background: linear-gradient(135deg, {COLORS['navy']} 0%, {COLORS['navy_mid']} 55%, {COLORS['royal']} 100%);
            color: #FFFFFF;
            padding: 1.45rem 1.75rem;
            border-radius: 14px;
            margin-bottom: 1.1rem;
            box-shadow: 0 8px 24px rgba(11, 37, 69, 0.12);
            border: 1px solid rgba(255,255,255,0.10);
        }}
        .cp-hero h1 {{
            margin: 0 0 0.25rem 0;
            font-size: 1.65rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #FFFFFF !important;
        }}
        .cp-hero p {{
            margin: 0;
            font-size: 0.94rem;
            color: #D7E6F8 !important;
        }}
        .cp-hero-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-bottom: 0.4rem;
        }}
        .cp-eyebrow {{
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #9CC5F6;
        }}

        /* Badges & Pills */
        .cp-badge {{
            display: inline-block;
            padding: 0.22rem 0.62rem;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            white-space: nowrap;
        }}
        .cp-badge-demo {{
            background: #FEF3C7;
            color: #92400E;
            border: 1px solid #F59E0B;
        }}
        .cp-badge-success {{
            background: {COLORS['success_bg']};
            color: {COLORS['success']};
            border: 1px solid #99E2CC;
        }}
        .cp-badge-warning {{
            background: {COLORS['warning_bg']};
            color: {COLORS['warning']};
            border: 1px solid #FCD34D;
        }}
        .cp-badge-danger {{
            background: {COLORS['danger_bg']};
            color: {COLORS['danger']};
            border: 1px solid #FCA5A5;
        }}
        .cp-badge-info {{
            background: {COLORS['info_bg']};
            color: {COLORS['info']};
            border: 1px solid #B2DDFF;
        }}
        .cp-badge-navy {{
            background: {COLORS['ice']};
            color: {COLORS['navy']};
            border: 1px solid {COLORS['border']};
        }}

        /* Notice Bar */
        .cp-notice {{
            background: #FFFBEB;
            border: 1px solid #FCD34D;
            border-left: 4px solid #D97706;
            color: #78350F;
            padding: 0.68rem 0.95rem;
            border-radius: 8px;
            font-size: 0.83rem;
            margin-bottom: 1.0rem;
            line-height: 1.45;
        }}
        .cp-info-box {{
            background: {COLORS['ice']};
            border: 1px solid {COLORS['border']};
            border-left: 4px solid {COLORS['royal']};
            color: {COLORS['navy']};
            padding: 0.72rem 1.0rem;
            border-radius: 8px;
            font-size: 0.86rem;
            margin-bottom: 1.0rem;
            line-height: 1.45;
        }}

        /* KPI Cards */
        .cp-kpi {{
            background: #FFFFFF;
            border: 1px solid {COLORS['border']};
            border-top: 3px solid {COLORS['royal']};
            border-radius: 12px;
            padding: 0.95rem 1.05rem;
            box-shadow: 0 2px 8px rgba(11, 37, 69, 0.04);
            height: 100%;
            margin-bottom: 0.6rem;
        }}
        .cp-kpi.navy {{
            border-top-color: {COLORS['navy']};
        }}
        .cp-kpi.success {{
            border-top-color: {COLORS['success']};
        }}
        .cp-kpi.sky {{
            border-top-color: {COLORS['sky']};
        }}
        .cp-kpi-label {{
            font-size: 0.74rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: {COLORS['muted']};
            margin-bottom: 0.25rem;
        }}
        .cp-kpi-value {{
            font-size: 1.52rem;
            font-weight: 800;
            color: {COLORS['navy']};
            line-height: 1.15;
            margin-bottom: 0.15rem;
        }}
        .cp-kpi-sub {{
            font-size: 0.76rem;
            color: {COLORS['muted']};
        }}

        /* Content Cards */
        .cp-card {{
            background: #FFFFFF;
            border: 1px solid {COLORS['border']};
            border-radius: 12px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 2px 10px rgba(11, 37, 69, 0.04);
            margin-bottom: 0.95rem;
        }}
        .cp-card h3 {{
            margin: 0 0 0.45rem 0;
            font-size: 1.02rem;
            font-weight: 700;
            color: {COLORS['navy']};
        }}
        .cp-card p {{
            font-size: 0.88rem;
            color: {COLORS['muted']};
            margin-bottom: 0.45rem;
            line-height: 1.48;
        }}

        /* Section Title */
        .cp-section-title {{
            font-size: 1.08rem;
            font-weight: 700;
            color: {COLORS['navy']};
            margin: 1.05rem 0 0.55rem 0;
            padding-bottom: 0.3rem;
            border-bottom: 2px solid {COLORS['ice']};
        }}

        /* Skill Chip */
        .cp-chip {{
            display: inline-block;
            background: {COLORS['ice']};
            color: {COLORS['navy']};
            border: 1px solid {COLORS['border']};
            border-radius: 6px;
            padding: 0.22rem 0.55rem;
            margin: 0.15rem 0.22rem 0.15rem 0;
            font-size: 0.80rem;
            font-weight: 600;
        }}
        .cp-chip-alt {{
            background: #F1F5F9;
            color: #334155;
            border-color: #CBD5E1;
        }}

        /* Round Stepper */
        .cp-round {{
            display: inline-flex;
            align-items: center;
            background: #FFFFFF;
            border: 1px solid {COLORS['border']};
            border-left: 3px solid {COLORS['royal']};
            border-radius: 8px;
            padding: 0.38rem 0.72rem;
            margin: 0.2rem 0.35rem 0.2rem 0;
            font-size: 0.82rem;
            font-weight: 600;
            color: {COLORS['navy']};
        }}

        /* Footer */
        .cp-footer {{
            margin-top: 2rem;
            padding: 0.9rem 1.1rem;
            background: #FFFFFF;
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            font-size: 0.78rem;
            color: {COLORS['muted']};
            text-align: center;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure, height: int = 360, title: str = "") -> go.Figure:
    """Apply clean institutional navy/white styling to any Plotly figure."""
    fig.update_layout(
        template="plotly_white",
        colorway=CHART_PALETTE,
        height=height,
        title=dict(text=title, font=dict(size=14, color=COLORS["navy"], family="Inter, Segoe UI, sans-serif"), x=0.01) if title else None,
        font=dict(family="Inter, Segoe UI, sans-serif", size=12, color=COLORS["text"]),
        paper_bgcolor="rgba(255,255,255,1)",
        plot_bgcolor="rgba(255,255,255,1)",
        margin=dict(l=28, r=20, t=46 if title else 22, b=36),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11),
        ),
        hoverlabel=dict(bgcolor=COLORS["navy"], font_color="#FFFFFF", font_size=12),
    )
    fig.update_xaxes(gridcolor="#E9EFF7", linecolor=COLORS["border"])
    fig.update_yaxes(gridcolor="#E9EFF7", linecolor=COLORS["border"])
    return fig
