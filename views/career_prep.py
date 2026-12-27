"""Career Preparation Guidance page."""

from __future__ import annotations

import html

import plotly.express as px
import streamlit as st

from config import COLORS
from db.repositories import list_career_guidance, list_departments
from services.analytics import get_skill_analytics
from ui.components import render_chip_list, render_page_header, render_section_title
from ui.styles import apply_plotly_theme


def render() -> None:
    render_page_header(
        "Career Preparation Guidance",
        "Structured preparation roadmaps tailored by department, target job role, and preferred industry — informed by recorded skills and core academic foundations.",
    )

    st.markdown(
        """
        <div class="cp-info-box">
            <strong>Guidance Disclaimer:</strong> This section is an educational <em>preparation guide</em>, not a placement prediction tool. Recommendations combine department fundamentals with historical synthetic skill patterns to help students plan their learning systematically.
        </div>
        """,
        unsafe_allow_html=True,
    )

    guidance_df = list_career_guidance()
    depts_df = list_departments()
    if guidance_df.empty:
        st.info("No career guidance records are configured yet.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        dept_labels = [f"{r['code']} — {r['name']}" for _, r in depts_df.iterrows()]
        sel_dept_lbl = st.selectbox("Your Department", dept_labels, key="prep_dept")
        sel_dept = sel_dept_lbl.split(" — ")[0]

    dept_rows = guidance_df[guidance_df["department_code"] == sel_dept].copy()
    with c2:
        roles = dept_rows["target_role"].unique().tolist() if not dept_rows.empty else guidance_df["target_role"].unique().tolist()
        sel_role = st.selectbox("Target Job Role", roles, key="prep_role")

    role_rows = dept_rows[dept_rows["target_role"] == sel_role] if not dept_rows.empty else guidance_df[guidance_df["target_role"] == sel_role]
    with c3:
        industries = role_rows["industry"].unique().tolist()
        sel_ind = st.selectbox("Preferred Industry", industries, key="prep_ind")

    rec = role_rows[role_rows["industry"] == sel_ind].iloc[0]

    render_section_title(f"Preparation Roadmap: {sel_dept} → {sel_role}")

    p1, p2 = st.columns(2)
    with p1:
        st.markdown(
            f"""
            <div class="cp-card" style="border-top:3px solid #0B2545;">
                <h3>Programming Languages</h3>
                <div>{render_chip_list(str(rec['programming_languages'] or ''))}</div>
                <h3 style="margin-top:0.95rem;">Technical Skills</h3>
                <div>{render_chip_list(str(rec['technical_skills'] or ''))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p2:
        st.markdown(
            f"""
            <div class="cp-card" style="border-top:3px solid #1D63B8;">
                <h3>Core Academic Subjects</h3>
                <div>{render_chip_list(str(rec['core_subjects'] or ''), alt=True)}</div>
                <h3 style="margin-top:0.95rem;">Industry Focus</h3>
                <span class="cp-badge cp-badge-info">{html.escape(str(sel_ind))}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    i1, i2 = st.columns(2)
    with i1:
        st.markdown(
            f"""
            <div class="cp-card" style="border-left:4px solid #1D63B8;">
                <h3>Interview Preparation Topics</h3>
                <p style="color:#172B4D;font-size:0.88rem;line-height:1.55;">{html.escape(str(rec['interview_topics']))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with i2:
        st.markdown(
            f"""
            <div class="cp-card" style="border-left:4px solid #0E7A5F;">
                <h3>Recommended Learning Areas</h3>
                <p style="color:#172B4D;font-size:0.88rem;line-height:1.55;">{html.escape(str(rec['learning_areas']))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Cross-reference real synthetic DB skill observations for this department
    render_section_title(f"Historical Context: Skills Frequently Recorded in {sel_dept} (Demo Data)")
    dept_skills, denom = get_skill_analytics(department_code=sel_dept)
    if not dept_skills.empty and denom > 0:
        plot_df = dept_skills.head(10).sort_values("pct_placed", ascending=True)
        fig = px.bar(
            plot_df,
            x="pct_placed",
            y="skill_name",
            color="category",
            orientation="h",
            text=plot_df["pct_placed"].apply(lambda v: f"{v:.1f}%"),
            labels={"pct_placed": "% of Placed Students", "skill_name": ""},
            color_discrete_map={
                "Programming Language": COLORS["navy"],
                "Technical Skill": COLORS["royal"],
                "Tool & Technology": COLORS["sky"],
                "Soft Skill": COLORS["success"],
            },
        )
        fig.update_traces(textposition="outside")
        fig.update_xaxes(range=[0, 114])
        apply_plotly_theme(fig, height=340, title=f"Top Recorded Skills Among Placed {sel_dept} Students (n={denom})")
        st.plotly_chart(fig, width="stretch")

    # Quick reference across all 8 departments
    render_section_title("All Departments Preparation Quick Reference")
    st.dataframe(
        guidance_df[["department_code", "target_role", "industry", "programming_languages", "technical_skills", "core_subjects"]].rename(
            columns={
                "department_code": "Dept",
                "target_role": "Target Role",
                "industry": "Industry",
                "programming_languages": "Languages",
                "technical_skills": "Key Technical Skills",
                "core_subjects": "Core Subjects",
            }
        ),
        width="stretch",
        hide_index=True,
    )
