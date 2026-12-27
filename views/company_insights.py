"""Company-Wise Placement Insights & Comparison page."""

from __future__ import annotations

import html

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import COLORS
from db.repositories import list_academic_years, list_companies
from services.analytics import get_company_detail_insights, get_top_companies
from ui.components import (
    render_chip_list,
    render_kpi_card,
    render_page_header,
    render_section_title,
)
from ui.styles import apply_plotly_theme


def render() -> None:
    render_page_header(
        "Company-Wise Placement Insights",
        "Analyze hiring history, department reach, compensation statistics, interview rounds, and skills recorded among students selected by each recruiter.",
    )

    comps_df = list_companies()
    if comps_df.empty:
        st.info("No companies found in the database.")
        return

    sel_company = st.selectbox("Select Recruiting Company", comps_df["name"].tolist(), key="insight_comp")
    data = get_company_detail_insights(sel_company)
    if not data:
        st.warning("Could not load insights for the selected company.")
        return

    prof = data["profile"]
    pkg = data["pkg_stats"]

    # Company Profile Card
    st.markdown(
        f"""
        <div class="cp-card">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.4rem;">
                <h3 style="margin:0;font-size:1.18rem;">{html.escape(str(prof['name']))}</h3>
                <div>
                    <span class="cp-badge cp-badge-navy">{html.escape(str(prof['industry']))}</span>
                    <span class="cp-badge cp-badge-info">{html.escape(str(prof['tier']))}</span>
                </div>
            </div>
            <p style="margin-top:0.45rem;">{html.escape(str(prof['description']))}</p>
            <div style="font-size:0.82rem;color:#475569;">
                <strong>HQ:</strong> {html.escape(str(prof['headquarters'] or 'India'))} &nbsp;|&nbsp;
                <strong>Departments Recruited:</strong> {html.escape(', '.join(data['departments']) or 'None recorded yet')} &nbsp;|&nbsp;
                <strong>Roles Offered:</strong> {html.escape(', '.join(data['job_roles']) or 'None recorded yet')}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Metric Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Students Selected", str(data["students_selected"]), f"Total offers: {data['offers_count']}", "success")
    with k2:
        render_kpi_card("Average Package", f"₹{pkg['avg']:.2f} LPA", "Across recorded offers", "royal")
    with k3:
        render_kpi_card("Median Package", f"₹{pkg['median']:.2f} LPA", f"Lowest: ₹{pkg['lowest']:.2f} LPA", "sky")
    with k4:
        render_kpi_card("Highest Package", f"₹{pkg['highest']:.2f} LPA", f"{len(data['departments'])} dept(s) hired", "navy")

    # Charts: Recruitment History + Department Breakdown
    cl, cr = st.columns([1.25, 1.0])
    with cl:
        hist = data["history"]
        if not hist.empty:
            fig_h = go.Figure()
            fig_h.add_trace(go.Bar(x=hist["year_label"], y=hist["students_selected"], name="Students Selected", marker_color=COLORS["navy"]))
            fig_h.add_trace(go.Bar(x=hist["year_label"], y=hist["offers_count"], name="Offers", marker_color=COLORS["royal"]))
            fig_h.add_trace(
                go.Scatter(
                    x=hist["year_label"],
                    y=hist["avg_package"],
                    name="Avg Package (LPA)",
                    yaxis="y2",
                    mode="lines+markers+text",
                    text=[f"₹{v:.1f}" for v in hist["avg_package"]],
                    textposition="top center",
                    line=dict(color=COLORS["success"], width=3),
                )
            )
            fig_h.update_layout(
                barmode="group",
                yaxis=dict(title="Count"),
                yaxis2=dict(title="Avg Package (LPA)", overlaying="y", side="right", showgrid=False),
            )
            apply_plotly_theme(fig_h, height=340, title=f"{sel_company} — Recruitment History")
            st.plotly_chart(fig_h, width="stretch")
        else:
            st.info("No historical selection records recorded for this company yet.")

    with cr:
        db_df = data["dept_breakdown"]
        if not db_df.empty:
            fig_db = px.bar(
                db_df,
                x="dept_code",
                y="offers",
                color="avg_package",
                text="offers",
                color_continuous_scale=["#93C5FD", "#1D63B8", "#0B2545"],
                labels={"dept_code": "Department", "offers": "Offers", "avg_package": "Avg LPA"},
            )
            fig_db.update_traces(textposition="outside")
            apply_plotly_theme(fig_db, height=340, title="Hiring Across Departments")
            st.plotly_chart(fig_db, width="stretch")
        else:
            st.info("No department breakdown available yet.")

    # Skills among selected students + Interview Rounds
    sc1, sc2 = st.columns([1.35, 1.0])
    with sc1:
        render_section_title("Skills Recorded Among Selected Students")
        sk_df = data["skills"]
        if not sk_df.empty:
            top_sk = sk_df.head(12).sort_values("pct_placed", ascending=True)
            fig_sk = px.bar(
                top_sk,
                x="pct_placed",
                y="skill_name",
                color="category",
                orientation="h",
                text=top_sk["pct_placed"].apply(lambda v: f"{v:.0f}%"),
                labels={"pct_placed": "% of Selected Students", "skill_name": ""},
                color_discrete_map={
                    "Programming Language": COLORS["navy"],
                    "Technical Skill": COLORS["royal"],
                    "Tool & Technology": COLORS["sky"],
                    "Soft Skill": COLORS["success"],
                },
            )
            fig_sk.update_traces(textposition="outside")
            fig_sk.update_xaxes(range=[0, 114])
            apply_plotly_theme(fig_sk, height=340, title=f"Top Skills (n={data['skill_denominator']} selected students)")
            st.plotly_chart(fig_sk, width="stretch")
        else:
            st.info("No skill records linked to selected students yet.")

    with sc2:
        render_section_title("Interview Rounds & Recent Drives")
        drives_df = data["drives"]
        if not drives_df.empty:
            latest_rounds = [r.strip() for r in str(drives_df.iloc[0]["selection_rounds"] or "").split("|") if r.strip()]
            st.markdown(
                f'<div class="cp-card"><h3 style="margin-bottom:0.45rem;">Typical Selection Process</h3>'
                + "".join(f'<div class="cp-round">{i}. {html.escape(r)}</div>' for i, r in enumerate(latest_rounds, 1))
                + f'<h3 style="margin-top:0.85rem;">Roles Offered</h3>{render_chip_list(data["job_roles"])}</div>',
                unsafe_allow_html=True,
            )
            st.dataframe(
                drives_df[["year_label", "job_role", "drive_date", "status"]].rename(
                    columns={"year_label": "Year", "job_role": "Role", "drive_date": "Drive Date", "status": "Status"}
                ),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("No drives recorded for this company.")

    # Cross-Company Comparison Charts
    render_section_title("Company-Wise Comparison")
    years_df = list_academic_years()
    cmp_year = st.selectbox("Comparison Academic Year", ["All Years"] + years_df["year_label"].tolist(), key="cmp_comp_yr")
    top_all = get_top_companies(year_label=cmp_year, limit=20)
    if not top_all.empty:
        fig_scatter = px.scatter(
            top_all,
            x="students_selected",
            y="avg_package",
            size="offers_count",
            color="tier",
            text="company_name",
            labels={"students_selected": "Students Selected", "avg_package": "Average Package (LPA)", "tier": "Tier"},
            hover_data=["industry", "median_package", "highest_package", "offers_count"],
            color_discrete_map={
                "Marquee": COLORS["navy"],
                "Super Dream": COLORS["royal"],
                "Dream": COLORS["sky"],
                "Standard": "#64748B",
            },
        )
        fig_scatter.update_traces(textposition="top center", textfont=dict(size=10))
        apply_plotly_theme(fig_scatter, height=400, title="Recruiter Landscape: Hiring Volume vs Average Package (LPA)")
        st.plotly_chart(fig_scatter, width="stretch")
