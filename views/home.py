"""Home Page — College Placement Overview."""

from __future__ import annotations

import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import COLORS
from db.repositories import list_academic_years, list_announcements, list_drives_full
from services.analytics import (
    get_department_summary,
    get_overview_metrics,
    get_placement_status_distribution,
    get_top_companies,
    get_yearly_trends,
)
from ui.components import (
    render_kpi_card,
    render_page_header,
    render_section_title,
    status_badge_html,
)
from ui.styles import apply_plotly_theme


def render() -> None:
    render_page_header(
        "College Placement Overview",
        "Centralised transparency portal for students and parents — live metrics calculated directly from institutional database records.",
        eyebrow="CampusPlacements  •  Institutional Transparency Portal",
    )

    years_df = list_academic_years()
    year_options = ["All Years"] + years_df["year_label"].tolist()
    fcol1, fcol2 = st.columns([1.4, 3.6])
    with fcol1:
        selected_year = st.selectbox("Academic Year Filter", year_options, index=0, key="home_year_filter")
    with fcol2:
        st.markdown(
            """
            <div class="cp-info-box" style="margin-top:1.35rem;margin-bottom:0.2rem;padding:0.52rem 0.9rem;">
                <strong>Privacy &amp; Accuracy:</strong> All statistics below are dynamically aggregated from SQLite. No personal student identifiers are shown on public pages.
            </div>
            """,
            unsafe_allow_html=True,
        )

    metrics = get_overview_metrics(selected_year)

    # Row 1: 4 Metric Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Graduating Students", f"{metrics['total_students']:,}", f"Cycle: {selected_year}", "navy")
    with c2:
        render_kpi_card("Students Placed", f"{metrics['total_placed']:,}", f"Unplaced: {metrics['total_unplaced']}  •  Higher Studies: {metrics['total_higher_studies']}", "success")
    with c3:
        render_kpi_card("Placement Percentage", f"{metrics['placement_pct']:.1f}%", "Placed ÷ Total graduating", "royal")
    with c4:
        render_kpi_card("Recruiting Companies", f"{metrics['total_companies']:,}", "Unique companies with drives/offers", "sky")

    # Row 2: 4 Metric Cards
    c5, c6, c7, c8 = st.columns(4)
    with c5:
        render_kpi_card("Total Placement Offers", f"{metrics['total_offers']:,}", "Includes dual/alternate offers", "navy")
    with c6:
        render_kpi_card("Average Package", f"₹{metrics['avg_package']:.2f} LPA", "Across recorded offers", "royal")
    with c7:
        render_kpi_card("Median Package", f"₹{metrics['median_package']:.2f} LPA", "Robust central package", "sky")
    with c8:
        render_kpi_card("Highest Package", f"₹{metrics['highest_package']:.2f} LPA", f"Lowest: ₹{metrics['lowest_package']:.2f} LPA", "success")

    # Row 3: Year-wise Trends + Placement Distribution
    col_l, col_r = st.columns([1.65, 1.0])
    with col_l:
        trends = get_yearly_trends()
        fig_trend = go.Figure()
        if not trends.empty:
            fig_trend.add_trace(
                go.Bar(
                    x=trends["year_label"],
                    y=trends["placed_students"],
                    name="Students Placed",
                    marker_color=COLORS["royal"],
                )
            )
            fig_trend.add_trace(
                go.Bar(
                    x=trends["year_label"],
                    y=trends["total_offers"],
                    name="Total Offers",
                    marker_color=COLORS["navy"],
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=trends["year_label"],
                    y=trends["placement_pct"],
                    name="Placement %",
                    yaxis="y2",
                    mode="lines+markers+text",
                    text=[f"{v:.1f}%" for v in trends["placement_pct"]],
                    textposition="top center",
                    line=dict(color=COLORS["success"], width=3),
                    marker=dict(size=9),
                )
            )
            fig_trend.update_layout(
                barmode="group",
                yaxis=dict(title="Count"),
                yaxis2=dict(title="Placement %", overlaying="y", side="right", range=[0, 108], showgrid=False),
            )
        apply_plotly_theme(fig_trend, height=360, title="Year-Wise Placement & Offer Trends")
        st.plotly_chart(fig_trend, width="stretch")

    with col_r:
        dist_df = get_placement_status_distribution(selected_year)
        if not dist_df.empty:
            color_map = {
                "Placed": COLORS["success"],
                "Unplaced": "#94A3B8",
                "Higher Studies": COLORS["sky"],
                "Opted Out": "#CBD5E1",
            }
            fig_dist = px.pie(
                dist_df,
                names="status",
                values="student_count",
                hole=0.56,
                color="status",
                color_discrete_map=color_map,
            )
            fig_dist.update_traces(textposition="inside", textinfo="percent+value")
            apply_plotly_theme(fig_dist, height=360, title=f"Overall Placement Distribution ({selected_year})")
            st.plotly_chart(fig_dist, width="stretch")
        else:
            st.info("No student records available for the selected year.")

    # Row 4: Department-wise Comparison + Top Recruiting Companies
    col_d1, col_d2 = st.columns([1.2, 1.0])
    with col_d1:
        dept_df = get_department_summary(selected_year)
        if not dept_df.empty:
            fig_dept = px.bar(
                dept_df,
                x="dept_code",
                y="placement_pct",
                color="avg_package",
                text=dept_df["placement_pct"].apply(lambda v: f"{v:.1f}%"),
                color_continuous_scale=["#8AB8EE", "#1D63B8", "#0B2545"],
                labels={"dept_code": "Department", "placement_pct": "Placement %", "avg_package": "Avg LPA"},
                hover_data=["dept_name", "total_students", "placed_students", "total_offers", "avg_package", "highest_package"],
            )
            fig_dept.update_traces(textposition="outside")
            fig_dept.update_yaxes(range=[0, 112])
            apply_plotly_theme(fig_dept, height=370, title="Department-Wise Placement Rate & Avg Package")
            st.plotly_chart(fig_dept, width="stretch")

    with col_d2:
        top_df = get_top_companies(selected_year, limit=10)
        if not top_df.empty:
            top_sorted = top_df.sort_values("students_selected", ascending=True)
            fig_comp = px.bar(
                top_sorted,
                x="students_selected",
                y="company_name",
                orientation="h",
                color="tier",
                text="students_selected",
                labels={"students_selected": "Students Selected", "company_name": ""},
                color_discrete_map={
                    "Marquee": COLORS["navy"],
                    "Super Dream": COLORS["royal"],
                    "Dream": COLORS["sky"],
                    "Standard": "#64748B",
                },
                hover_data=["industry", "offers_count", "avg_package", "highest_package"],
            )
            fig_comp.update_traces(textposition="outside")
            apply_plotly_theme(fig_comp, height=370, title="Top Recruiting Companies (by Students Selected)")
            st.plotly_chart(fig_comp, width="stretch")

    # Row 5: Upcoming Drives & Recent Announcements
    col_u, col_a = st.columns([1.25, 1.0])
    with col_u:
        render_section_title("Upcoming & Active Recruitment Drives")
        drives_df = list_drives_full()
        upcoming_df = drives_df[drives_df["status"].isin(["Active", "Upcoming"])].head(6) if not drives_df.empty else pd.DataFrame()
        if upcoming_df.empty:
            st.info("No upcoming or active drives scheduled currently.")
        else:
            for _, row in upcoming_df.iterrows():
                pkg_txt = (
                    f"₹{row['package_min_lpa']:.1f}–{row['package_max_lpa']:.1f} LPA"
                    if int(row["package_disclosed"] or 0) == 1 and pd.notna(row["package_min_lpa"])
                    else "Not Disclosed"
                )
                badge = status_badge_html(row["status"])
                st.markdown(
                    f"""
                    <div class="cp-card" style="padding:0.78rem 1.0rem;margin-bottom:0.55rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                            <strong style="color:#0B2545;font-size:0.95rem;">{html.escape(str(row['company_name']))}</strong>
                            {badge}
                        </div>
                        <div style="font-size:0.84rem;color:#1D63B8;font-weight:600;margin:0.15rem 0;">{html.escape(str(row['job_role']))}</div>
                        <div style="font-size:0.78rem;color:#5A6E85;">
                            Depts: <strong>{html.escape(str(row['eligible_departments']))}</strong> &nbsp;|&nbsp;
                            Min CGPA: <strong>{row['min_cgpa']:.1f}</strong> &nbsp;|&nbsp;
                            Package: <strong>{html.escape(pkg_txt)}</strong> &nbsp;|&nbsp;
                            Drive: <strong>{html.escape(str(row['drive_date']))}</strong>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with col_a:
        render_section_title("Recent Placement Announcements")
        ann_df = list_announcements(active_only=True).head(6)
        if ann_df.empty:
            st.info("No announcements published yet.")
        else:
            for _, row in ann_df.iterrows():
                cat_badge = status_badge_html(row["category"])
                st.markdown(
                    f"""
                    <div class="cp-card" style="padding:0.78rem 1.0rem;margin-bottom:0.55rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                            <strong style="color:#0B2545;font-size:0.90rem;">{html.escape(str(row['title']))}</strong>
                            <span style="font-size:0.74rem;color:#5A6E85;white-space:nowrap;">{html.escape(str(row['published_date']))}</span>
                        </div>
                        <div style="margin:0.2rem 0 0.3rem 0;">{cat_badge}</div>
                        <div style="font-size:0.81rem;color:#475569;line-height:1.42;">{html.escape(str(row['content']))}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
