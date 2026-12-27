"""Skills & Placement Insights page."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from config import COLORS, SKILL_CATEGORIES
from services.analytics import (
    get_department_skill_heatmap,
    get_role_skill_matrix,
    get_skill_analytics,
    get_skill_filter_options,
)
from ui.components import render_kpi_card, render_page_header, render_section_title
from ui.styles import apply_plotly_theme


def render() -> None:
    render_page_header(
        "Skills & Placement Insights",
        "Explore the technical, programming, tool, and soft skills recorded among placed students across all eight departments, roles, and companies.",
    )

    opts = get_skill_filter_options()
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1:
        dept = st.selectbox("Department", opts["departments"], index=0, key="skill_dept")
    with fc2:
        year = st.selectbox("Academic Year", opts["years"], index=0, key="skill_year")
    with fc3:
        role = st.selectbox("Job Role", opts["roles"], index=0, key="skill_role")
    with fc4:
        comp = st.selectbox("Company", opts["companies"], index=0, key="skill_comp")

    skills_df, total_placed = get_skill_analytics(
        department_code=dept,
        year_label=year,
        job_role=role,
        company_name=comp,
    )

    st.markdown(
        '<div class="cp-info-box"><strong>Methodology Note:</strong> Percentages show the share of <em>matching placed students</em> recorded as possessing each skill in the synthetic demonstration dataset. Students carry diverse, non-uniform skill profiles — possession of a skill does not guarantee placement.</div>',
        unsafe_allow_html=True,
    )

    if total_placed == 0 or skills_df.empty:
        st.warning("No placed student skill records match the selected filters. Try broadening one or more filters.")
        return

    top_row = skills_df.iloc[0]
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Matching Placed Students", str(total_placed), "Denominator for percentages", "navy")
    with k2:
        render_kpi_card("Distinct Skills Recorded", str(len(skills_df)), "Across 4 skill categories", "royal")
    with k3:
        render_kpi_card("Most Frequent Skill", str(top_row["skill_name"]), f"{top_row['pct_placed']:.1f}% of placed cohort", "success")
    with k4:
        cat_counts = skills_df.groupby("category")["skill_name"].count().to_dict()
        render_kpi_card("Tech / Prog Skills", f"{cat_counts.get('Technical Skill', 0)} / {cat_counts.get('Programming Language', 0)}", "Technical / Languages", "sky")

    # Top Skills % Chart
    render_section_title("Most Frequently Recorded Skills (% of Placed Students)")
    top_n = st.slider("Number of top skills to display", min_value=6, max_value=25, value=14, key="skill_top_n")
    plot_df = skills_df.head(top_n).sort_values("pct_placed", ascending=True)
    fig_top = px.bar(
        plot_df,
        x="pct_placed",
        y="skill_name",
        color="category",
        orientation="h",
        text=plot_df["pct_placed"].apply(lambda v: f"{v:.1f}%"),
        labels={"pct_placed": "% of Placed Students", "skill_name": "", "category": "Category"},
        hover_data=["student_count"],
        color_discrete_map={
            "Programming Language": COLORS["navy"],
            "Technical Skill": COLORS["royal"],
            "Tool & Technology": COLORS["sky"],
            "Soft Skill": COLORS["success"],
        },
    )
    fig_top.update_traces(textposition="outside")
    fig_top.update_xaxes(range=[0, 112])
    apply_plotly_theme(fig_top, height=max(370, top_n * 24), title="Skill Prevalence Among Placed Students (%)")
    st.plotly_chart(fig_top, width="stretch")

    # Category-wise Breakdown Tabs
    render_section_title("Skill Breakdown by Category")
    cat_tabs = st.tabs(SKILL_CATEGORIES)
    for tab, category in zip(cat_tabs, SKILL_CATEGORIES):
        with tab:
            sub = skills_df[skills_df["category"] == category].copy()
            if sub.empty:
                st.info(f"No {category.lower()} records for the current filter selection.")
                continue
            col_c, col_t = st.columns([1.4, 1.0])
            with col_c:
                sub_plot = sub.head(12).sort_values("pct_placed", ascending=True)
                fig_cat = px.bar(
                    sub_plot,
                    x="pct_placed",
                    y="skill_name",
                    orientation="h",
                    text=sub_plot["pct_placed"].apply(lambda v: f"{v:.1f}%"),
                    color_discrete_sequence=[COLORS["royal"]],
                    labels={"pct_placed": "% of Placed Students", "skill_name": ""},
                )
                fig_cat.update_traces(textposition="outside")
                fig_cat.update_xaxes(range=[0, 112])
                apply_plotly_theme(fig_cat, height=320, title=f"{category}s")
                st.plotly_chart(fig_cat, width="stretch")
            with col_t:
                st.dataframe(
                    sub[["skill_name", "student_count", "pct_placed"]].rename(
                        columns={"skill_name": "Skill", "student_count": "Students", "pct_placed": "% of Placed"}
                    ),
                    width="stretch",
                    hide_index=True,
                )

    # Department-wise Skill Heatmap (All 8 Departments)
    render_section_title("Department-Wise Skill Distribution Matrix (All 8 Departments)")
    heat_df = get_department_skill_heatmap()
    if not heat_df.empty:
        fig_hm = px.imshow(
            heat_df,
            text_auto=".0f",
            aspect="auto",
            color_continuous_scale=["#F4F7FB", "#93C5FD", "#1D63B8", "#0B2545"],
            labels=dict(x="Skill", y="Department", color="% Placed"),
        )
        apply_plotly_theme(fig_hm, height=380, title="% of Placed Students Recording Top Skills Across Departments")
        st.plotly_chart(fig_hm, width="stretch")

    # Skills Associated with Job Roles
    render_section_title("Skills Associated with Different Job Roles")
    role_matrix = get_role_skill_matrix(department_code=dept)
    if not role_matrix.empty:
        top_per_role = role_matrix.groupby("job_role", sort=False).head(6)
        summarized = (
            top_per_role.groupby("job_role", as_index=False)["skill_name"]
            .apply(lambda s: ", ".join(s.tolist()))
            .rename(columns={"job_role": "Job Role", "skill_name": "Top Recorded Skills (Demo Data)"})
        )
        st.dataframe(summarized, width="stretch", hide_index=True)
