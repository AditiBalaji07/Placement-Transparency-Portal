"""Upcoming Company Recruitment & Schedule page."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import streamlit as st

from config import COLORS, DEPARTMENTS, DRIVE_STATUSES
from db.repositories import list_drives_full
from ui.components import render_kpi_card, render_page_header, render_section_title, status_badge_html
from ui.styles import apply_plotly_theme


def _format_package(row: pd.Series) -> str:
    if int(row["package_disclosed"] or 0) == 1 and pd.notna(row["package_min_lpa"]):
        lo = float(row["package_min_lpa"])
        hi = float(row["package_max_lpa"]) if pd.notna(row["package_max_lpa"]) else lo
        return f"₹{lo:.1f}–{hi:.1f} LPA" if hi > lo else f"₹{lo:.1f} LPA"
    return "Not Disclosed"


def render() -> None:
    render_page_header(
        "Upcoming Company Recruitment",
        "Track upcoming, active, and completed placement drives with eligibility snapshots, deadlines, compensation disclosures, and calendar timelines.",
    )

    drives_df = list_drives_full()
    if drives_df.empty:
        st.info("No recruitment drives found in the database.")
        return

    drives_df["package_display"] = drives_df.apply(_format_package, axis=1)

    # Top KPI summary
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Active Drives", str(int((drives_df["status"] == "Active").sum())), "Applications open now", "success")
    with c2:
        render_kpi_card("Upcoming Drives", str(int((drives_df["status"] == "Upcoming").sum())), "Scheduled ahead", "royal")
    with c3:
        render_kpi_card("Completed Drives", str(int((drives_df["status"] == "Completed").sum())), "Across all cycles", "navy")
    with c4:
        open_vac = drives_df[drives_df["status"].isin(["Active", "Upcoming"])]["vacancies"].dropna().sum()
        render_kpi_card("Listed Vacancies", str(int(open_vac)), "Active & upcoming drives", "sky")

    # Search & Filters
    f1, f2, f3, f4, f5 = st.columns([1.6, 1.0, 1.2, 1.3, 1.1])
    with f1:
        query = st.text_input("Search company or role", placeholder="e.g. NexaCloud, Engineer, Analyst", key="upc_search")
    with f2:
        dept_filter = st.selectbox("Department", ["All"] + [d[0] for d in DEPARTMENTS], key="upc_dept")
    with f3:
        ind_filter = st.selectbox("Industry", ["All"] + sorted(drives_df["industry"].unique().tolist()), key="upc_ind")
    with f4:
        role_filter = st.selectbox("Job Role", ["All"] + sorted(drives_df["job_role"].unique().tolist()), key="upc_role")
    with f5:
        status_filter = st.multiselect("Status", DRIVE_STATUSES, default=["Active", "Upcoming"], key="upc_status")

    filtered = drives_df.copy()
    if status_filter:
        filtered = filtered[filtered["status"].isin(status_filter)]
    if dept_filter != "All":
        filtered = filtered[
            filtered["eligible_departments"].fillna("").apply(lambda s: dept_filter in [x.strip() for x in s.split(",")])
        ]
    if ind_filter != "All":
        filtered = filtered[filtered["industry"] == ind_filter]
    if role_filter != "All":
        filtered = filtered[filtered["job_role"] == role_filter]
    if query.strip():
        q = query.strip().lower()
        filtered = filtered[
            filtered["company_name"].str.lower().str.contains(q, na=False)
            | filtered["job_role"].str.lower().str.contains(q, na=False)
            | filtered["industry"].str.lower().str.contains(q, na=False)
        ]

    # View Tabs: Cards / Calendar Schedule / Searchable Table
    tab_cards, tab_cal, tab_tbl = st.tabs(["Drive Cards", "Recruitment Schedule Calendar", "Table View"])

    with tab_cards:
        if filtered.empty:
            st.warning("No recruitment drives match your filters.")
        else:
            for _, row in filtered.iterrows():
                badge = status_badge_html(row["status"])
                backlog_txt = "No Active Backlogs" if row["max_active_backlogs"] == 0 else f"Max {int(row['max_active_backlogs'])} Active"
                vac_txt = str(int(row["vacancies"])) if pd.notna(row["vacancies"]) else "Not Disclosed"
                st.markdown(
                    f"""
                    <div class="cp-card">
                        <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.5rem;">
                            <div>
                                <h3 style="margin-bottom:0.1rem;">{html.escape(str(row['company_name']))} &nbsp;<span class="cp-badge cp-badge-navy">{html.escape(str(row['industry']))}</span></h3>
                                <div style="color:#1D63B8;font-weight:600;font-size:0.92rem;">{html.escape(str(row['job_role']))} &nbsp;•&nbsp; {html.escape(str(row['job_location']))} &nbsp;•&nbsp; Batch {html.escape(str(row['year_label']))}</div>
                            </div>
                            <div>{badge}</div>
                        </div>
                        <p style="margin-top:0.5rem;">{html.escape(str(row['company_description']))}</p>
                        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:0.55rem;background:#F4F7FB;padding:0.7rem 0.85rem;border-radius:8px;font-size:0.81rem;margin-top:0.45rem;">
                            <div><span style="color:#5A6E85;">Eligible Depts</span><br/><strong>{html.escape(str(row['eligible_departments']))}</strong></div>
                            <div><span style="color:#5A6E85;">Min CGPA / Backlogs</span><br/><strong>{row['min_cgpa']:.1f} CGPA &nbsp;|&nbsp; {html.escape(backlog_txt)}</strong></div>
                            <div><span style="color:#5A6E85;">Salary Package</span><br/><strong>{html.escape(str(row['package_display']))}</strong></div>
                            <div><span style="color:#5A6E85;">Vacancies</span><br/><strong>{html.escape(vac_txt)}</strong></div>
                            <div><span style="color:#5A6E85;">App Opens → Deadline</span><br/><strong>{html.escape(str(row['app_open_date'] or 'TBA'))} → {html.escape(str(row['app_deadline'] or 'TBA'))}</strong></div>
                            <div><span style="color:#5A6E85;">Recruitment Date</span><br/><strong>{html.escape(str(row['drive_date'] or 'TBA'))}</strong></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with tab_cal:
        render_section_title("Recruitment Timeline (Application Window → Drive Date)")
        sched = filtered.dropna(subset=["app_open_date", "drive_date"]).copy()
        if sched.empty:
            st.info("No drives with dated schedules match the current filter.")
        else:
            sched["label"] = sched["company_name"] + " — " + sched["job_role"]
            fig_tl = px.timeline(
                sched.sort_values("drive_date", ascending=False),
                x_start="app_open_date",
                x_end="drive_date",
                y="label",
                color="status",
                color_discrete_map={
                    "Active": COLORS["success"],
                    "Upcoming": COLORS["royal"],
                    "Completed": "#94A3B8",
                },
                hover_data=["eligible_departments", "package_display", "app_deadline", "vacancies"],
            )
            fig_tl.update_yaxes(autorange="reversed", title="")
            fig_tl.update_xaxes(title="Schedule Date")
            apply_plotly_theme(fig_tl, height=max(340, len(sched) * 34), title="Calendar-Style Drive Schedule")
            st.plotly_chart(fig_tl, width="stretch")

    with tab_tbl:
        cols = [
            "company_name", "industry", "job_role", "year_label", "eligible_departments",
            "min_cgpa", "max_active_backlogs", "package_display", "app_open_date",
            "app_deadline", "drive_date", "vacancies", "status",
        ]
        st.dataframe(
            filtered[cols].rename(
                columns={
                    "company_name": "Company",
                    "industry": "Industry",
                    "job_role": "Job Role",
                    "year_label": "Academic Year",
                    "eligible_departments": "Eligible Depts",
                    "min_cgpa": "Min CGPA",
                    "max_active_backlogs": "Max Backlogs",
                    "package_display": "Salary Package",
                    "app_open_date": "App Open",
                    "app_deadline": "Deadline",
                    "drive_date": "Drive Date",
                    "vacancies": "Vacancies",
                    "status": "Status",
                }
            ),
            width="stretch",
            hide_index=True,
        )
