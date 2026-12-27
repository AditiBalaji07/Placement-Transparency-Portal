"""Main Streamlit entrypoint for CampusPlacements.

Run locally with:
    python -m streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from config import APP_SUBTITLE, APP_TITLE, INSTITUTION_NAME
from db.seed_data import seed_database
from ui.components import render_footer
from ui.styles import inject_custom_css
from views import (
    admin,
    career_prep,
    company_eligibility,
    company_insights,
    departments,
    home,
    reports_view,
    skills,
    upcoming,
)

st.set_page_config(
    page_title=f"{APP_TITLE} — {APP_SUBTITLE}",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def _bootstrap_database() -> bool:
    """Ensure SQLite schema and synthetic DEMONSTRATION DATA exist on first boot."""
    return seed_database()


NAV_ITEMS = {
    "🏠  Home Overview": home.render,
    "🏛️  Department Analytics": departments.render,
    "💡  Skills & Insights": skills.render,
    "📅  Upcoming Drives": upcoming.render,
    "✅  Eligibility & Cutoffs": company_eligibility.render,
    "🏢  Company Insights": company_insights.render,
    "🎯  Career Preparation": career_prep.render,
    "📥  Reports & Downloads": reports_view.render,
    "🔒  Admin Dashboard": admin.render,
}


def main() -> None:
    _bootstrap_database()
    inject_custom_css()

    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding:0.4rem 0.2rem 0.8rem 0.2rem;">
                <div style="font-size:1.25rem;font-weight:800;letter-spacing:-0.02em;color:#FFFFFF;">🎓 {APP_TITLE}</div>
                <div style="font-size:0.78rem;color:#B8D0EC;margin-top:0.18rem;">{INSTITUTION_NAME}</div>
                <div style="margin-top:0.55rem;">
                    <span style="display:inline-block;background:#FEF3C7;color:#92400E;font-size:0.68rem;font-weight:700;padding:0.16rem 0.5rem;border-radius:999px;">
                        DEMONSTRATION DATA
                    </span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")
        selected = st.radio(
            "Navigation",
            list(NAV_ITEMS.keys()),
            label_visibility="collapsed",
            key="main_nav",
        )
        st.markdown("---")
        st.markdown(
            """
            <div style="font-size:0.75rem;color:#C4D6EB;line-height:1.45;padding:0 0.2rem;">
                <strong>Portal Audience:</strong><br/>
                • Public Portal: Students &amp; Parents (anonymized stats only)<br/>
                • Admin Dashboard: Placement Officers (authenticated CRUD)<br/><br/>
                <strong>Departments Covered (8):</strong><br/>
                CS · AI &amp; DS · AI &amp; ML · ECE · EEE · IEM · MECH · CIVIL
            </div>
            """,
            unsafe_allow_html=True,
        )

    NAV_ITEMS[selected]()
    render_footer()


if __name__ == "__main__":
    main()
