"""Reusable UI widgets and formatting helpers."""

from __future__ import annotations

import html

import streamlit as st

from config import DEMO_BADGE_TEXT, DEMO_DISCLAIMER, INSTITUTION_NAME


def render_page_header(title: str, subtitle: str, eyebrow: str = INSTITUTION_NAME, show_demo_banner: bool = True) -> None:
    """Render the institutional navy hero header and optional demo transparency bar."""
    st.markdown(
        f"""
        <div class="cp-hero">
            <div class="cp-hero-top">
                <span class="cp-eyebrow">{html.escape(eyebrow)}</span>
                <span class="cp-badge cp-badge-demo">{html.escape(DEMO_BADGE_TEXT)}</span>
            </div>
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if show_demo_banner:
        st.markdown(
            f'<div class="cp-notice"><strong>Transparency Notice:</strong> {html.escape(DEMO_DISCLAIMER)}</div>',
            unsafe_allow_html=True,
        )


def render_kpi_card(label: str, value: str, subtext: str = "", accent: str = "royal") -> None:
    cls = accent if accent in {"navy", "success", "sky"} else ""
    st.markdown(
        f"""
        <div class="cp-kpi {cls}">
            <div class="cp-kpi-label">{html.escape(label)}</div>
            <div class="cp-kpi-value">{html.escape(value)}</div>
            <div class="cp-kpi-sub">{html.escape(subtext)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(text: str) -> None:
    st.markdown(f'<div class="cp-section-title">{html.escape(text)}</div>', unsafe_allow_html=True)


def status_badge_html(status: str) -> str:
    s = (status or "").strip()
    if s in {"Active", "Selected", "Placed", "Official Requirement", "Accepted"}:
        cls = "cp-badge-success"
    elif s in {"Upcoming", "Shortlisted", "Historical Shortlist", "Offered"}:
        cls = "cp-badge-info"
    elif s in {"Estimated / Unverified", "Interviewed"}:
        cls = "cp-badge-warning"
    elif s in {"Rejected", "Unplaced", "Declined"}:
        cls = "cp-badge-danger"
    else:
        cls = "cp-badge-navy"
    return f'<span class="cp-badge {cls}">{html.escape(s)}</span>'


def render_chip_list(items: str | list[str], alt: bool = False) -> str:
    if isinstance(items, str):
        tokens = [t.strip() for t in items.split(",") if t.strip()]
    else:
        tokens = [str(t).strip() for t in items if str(t).strip()]
    if not tokens:
        return '<span style="color:#5A6E85;font-size:0.84rem;">Not specified / Not required</span>'
    cls = "cp-chip cp-chip-alt" if alt else "cp-chip"
    return " ".join(f'<span class="{cls}">{html.escape(t)}</span>' for t in tokens)


def render_footer() -> None:
    st.markdown(
        """
        <div class="cp-footer">
            <strong>CampusPlacements</strong> — College Placement Transparency &amp; Career Insights Portal &nbsp;|&nbsp;
            Public views aggregate anonymized metrics only; individual student records are restricted to authenticated administrators.<br/>
            <span style="color:#92400E;"><strong>DEMONSTRATION DATA:</strong> All figures, companies, packages, and cutoffs are synthetic sample data.</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
