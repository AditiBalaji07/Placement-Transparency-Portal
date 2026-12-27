"""Department-Wise Placement Analytics page covering all eight departments."""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import COLORS
from db.repositories import list_academic_years, list_departments
from services.analytics import (
    get_department_summary,
    get_salary_analytics_df,
    get_yearly_trends,
)
from ui.components import render_kpi_card, render_page_header, render_section_title
from ui.styles import apply_plotly_theme


def render() -> None:
    render_page_header(
        "Department-Wise Placement Analytics",
        "Inspect placement rates, salary benchmarks, recruiting activity, and multi-year trends across all eight engineering departments.",
    )

    depts_df = list_departments()
    years_df = list_academic_years()

    dept_options = [f"{r['code']} — {r['name']}" for _, r in depts_df.iterrows()]
    c_sel1, c_sel2 = st.columns([2.2, 1.2])
    with c_sel1:
        selected_label = st.selectbox("Select Department", dept_options, index=0, key="dept_select")
        selected_code = selected_label.split(" — ")[0]
    with c_sel2:
        selected_year = st.selectbox(
            "Filter by Academic Year",
            ["All Years"] + years_df["year_label"].tolist(),
            index=0,
            key="dept_year_select",
        )

    summary_df = get_department_summary(selected_year)
    row = summary_df[summary_df["dept_code"] == selected_code].iloc[0]

    st.markdown(
        f'<div class="cp-info-box"><strong>{row["dept_code"]} — {row["dept_name"]}:</strong> {row["description"]}</div>',
        unsafe_allow_html=True,
    )

    # Department KPI Grid
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Graduating Students", str(int(row["total_students"])), f"Academic Year: {selected_year}", "navy")
    with k2:
        render_kpi_card("Placed Students", str(int(row["placed_students"])), f"Higher Studies: {int(row['higher_studies'])}", "success")
    with k3:
        render_kpi_card("Unplaced Students", str(int(row["unplaced_students"])), "Actively seeking placement", "sky")
    with k4:
        render_kpi_card("Placement Percentage", f"{row['placement_pct']:.1f}%", "Department placement rate", "royal")

    k5, k6, k7, k8 = st.columns(4)
    with k5:
        render_kpi_card("Average Package", f"₹{row['avg_package']:.2f} LPA", "Mean of recorded offers", "royal")
    with k6:
        render_kpi_card("Median Package", f"₹{row['median_package']:.2f} LPA", "Middle recorded offer", "sky")
    with k7:
        render_kpi_card("Highest Package", f"₹{row['highest_package']:.2f} LPA", "Peak offer in selection", "success")
    with k8:
        render_kpi_card(
            "Companies / Offers",
            f"{int(row['recruiting_companies'])} / {int(row['total_offers'])}",
            "Unique recruiters / Total offers",
            "navy",
        )

    # Selected Department Year-Wise Comparison
    col_l, col_r = st.columns([1.25, 1.0])
    with col_l:
        yr_trends = get_yearly_trends(department_code=selected_code)
        fig_yr = go.Figure()
        if not yr_trends.empty:
            fig_yr.add_trace(
                go.Bar(x=yr_trends["year_label"], y=yr_trends["placed_students"], name="Placed", marker_color=COLORS["royal"])
            )
            fig_yr.add_trace(
                go.Bar(x=yr_trends["year_label"], y=yr_trends["unplaced_students"], name="Unplaced", marker_color="#94A3B8")
            )
            fig_yr.add_trace(
                go.Scatter(
                    x=yr_trends["year_label"],
                    y=yr_trends["placement_pct"],
                    name="Placement %",
                    yaxis="y2",
                    mode="lines+markers+text",
                    text=[f"{v:.1f}%" for v in yr_trends["placement_pct"]],
                    textposition="top center",
                    line=dict(color=COLORS["success"], width=3),
                )
            )
            fig_yr.update_layout(
                barmode="group",
                yaxis=dict(title="Students"),
                yaxis2=dict(title="Placement %", overlaying="y", side="right", range=[0, 112], showgrid=False),
            )
        apply_plotly_theme(fig_yr, height=350, title=f"{selected_code} — Year-Wise Placement Comparison")
        st.plotly_chart(fig_yr, width="stretch")

    with col_r:
        fig_sal_yr = px.line(
            yr_trends,
            x="year_label",
            y=["avg_package", "median_package", "highest_package"],
            markers=True,
            labels={"year_label": "Academic Year", "value": "Package (LPA)", "variable": "Metric"},
            color_discrete_map={
                "avg_package": COLORS["royal"],
                "median_package": COLORS["sky"],
                "highest_package": COLORS["navy"],
            },
        )
        apply_plotly_theme(fig_sal_yr, height=350, title=f"{selected_code} — Salary Trend (LPA)")
        st.plotly_chart(fig_sal_yr, width="stretch")

    # Cross-Department Comparison (All 8 Departments)
    render_section_title(f"All Eight Departments Comparison ({selected_year})")
    tab1, tab2, tab3, tab4 = st.tabs([
        "Placement Rate Comparison",
        "Salary Comparison (Avg / Median / Highest)",
        "Package Distribution (Box Plot)",
        "Summary Table",
    ])

    with tab1:
        fig_cmp = go.Figure()
        fig_cmp.add_trace(
            go.Bar(
                name="Placement %",
                x=summary_df["dept_code"],
                y=summary_df["placement_pct"],
                text=summary_df["placement_pct"].apply(lambda v: f"{v:.1f}%"),
                textposition="outside",
                marker_color=[COLORS["navy"] if c == selected_code else COLORS["royal"] for c in summary_df["dept_code"]],
            )
        )
        fig_cmp.update_yaxes(range=[0, 112], title="Placement %")
        apply_plotly_theme(fig_cmp, height=370, title="Placement Percentage Across All 8 Departments")
        st.plotly_chart(fig_cmp, width="stretch")

    with tab2:
        fig_pkg = go.Figure()
        fig_pkg.add_trace(go.Bar(name="Average LPA", x=summary_df["dept_code"], y=summary_df["avg_package"], marker_color=COLORS["royal"]))
        fig_pkg.add_trace(go.Bar(name="Median LPA", x=summary_df["dept_code"], y=summary_df["median_package"], marker_color=COLORS["sky"]))
        fig_pkg.add_trace(go.Bar(name="Highest LPA", x=summary_df["dept_code"], y=summary_df["highest_package"], marker_color=COLORS["navy"]))
        fig_pkg.update_layout(barmode="group", yaxis_title="Package (LPA)")
        apply_plotly_theme(fig_pkg, height=370, title="Salary Benchmarks Across All 8 Departments (LPA)")
        st.plotly_chart(fig_pkg, width="stretch")

    with tab3:
        sal_df = get_salary_analytics_df(selected_year)
        if not sal_df.empty:
            fig_box = px.box(
                sal_df,
                x="dept_code",
                y="package_lpa",
                color="dept_code",
                points="all",
                labels={"dept_code": "Department", "package_lpa": "Offer Package (LPA)"},
            )
            fig_box.update_layout(showlegend=False)
            apply_plotly_theme(fig_box, height=380, title="Anonymized Offer Package Spread by Department")
            st.plotly_chart(fig_box, width="stretch")
        else:
            st.info("No offer records available to plot salary distribution.")

    with tab4:
        display_df = summary_df[
            ["dept_code", "dept_name", "total_students", "placed_students", "unplaced_students", "higher_studies", "placement_pct", "recruiting_companies", "total_offers", "avg_package", "median_package", "highest_package"]
        ].rename(
            columns={
                "dept_code": "Code",
                "dept_name": "Department",
                "total_students": "Graduating",
                "placed_students": "Placed",
                "unplaced_students": "Unplaced",
                "higher_studies": "Higher Studies",
                "placement_pct": "Placement %",
                "recruiting_companies": "Companies",
                "total_offers": "Offers",
                "avg_package": "Avg LPA",
                "median_package": "Median LPA",
                "highest_package": "Highest LPA",
            }
        )
        st.dataframe(display_df, width="stretch", hide_index=True)
