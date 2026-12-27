"""Company-Wise Eligibility Criteria and Interview Cutoffs page."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from db.repositories import list_drives_full
from ui.components import (
    render_chip_list,
    render_kpi_card,
    render_page_header,
    render_section_title,
    status_badge_html,
)


def render() -> None:
    render_page_header(
        "Company Eligibility & Interview Cutoffs",
        "Detailed academic requirements, technical expectations, selection rounds, and transparent distinction between official eligibility criteria and historical shortlisting data.",
    )

    drives_df = list_drives_full()
    if drives_df.empty:
        st.info("No company eligibility records available yet.")
        return

    c1, c2, c3 = st.columns([1.8, 1.4, 1.0])
    with c1:
        companies = sorted(drives_df["company_name"].unique().tolist())
        sel_company = st.selectbox("Select Company", companies, key="elig_comp")
    comp_drives = drives_df[drives_df["company_name"] == sel_company].copy()
    with c2:
        role_opts = [
            f"{r['job_role']} ({r['year_label']} • {r['status']})"
            for _, r in comp_drives.iterrows()
        ]
        sel_idx = st.selectbox("Select Drive / Role", range(len(role_opts)), format_func=lambda i: role_opts[i], key="elig_role")
    with c3:
        row = comp_drives.iloc[sel_idx]
        st.markdown(
            f"<div style='margin-top:1.7rem;'>{status_badge_html(row['status'])} &nbsp; <span class='cp-badge cp-badge-navy'>{html.escape(str(row['tier']))}</span></div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="cp-info-box">
            <strong>Cutoff Transparency Standard:</strong> <em>Official Minimum Eligibility</em> reflects stated drive criteria. <em>Historical Shortlist</em> reflects past synthetic applicant trends. <em>Estimated / Unverified</em> or <em>Not Disclosed</em> figures are never presented as official company rules.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Company Overview Card
    pkg_txt = (
        f"₹{row['package_min_lpa']:.1f}–{row['package_max_lpa']:.1f} LPA"
        if int(row["package_disclosed"] or 0) == 1 and pd.notna(row["package_min_lpa"])
        else "Not Disclosed"
    )
    st.markdown(
        f"""
        <div class="cp-card">
            <h3>{html.escape(str(row['company_name']))} — {html.escape(str(row['job_role']))}</h3>
            <p>{html.escape(str(row['company_description']))}</p>
            <div style="font-size:0.84rem;color:#334155;">
                <strong>Industry:</strong> {html.escape(str(row['industry']))} &nbsp;|&nbsp;
                <strong>Location:</strong> {html.escape(str(row['job_location']))} &nbsp;|&nbsp;
                <strong>Academic Year:</strong> {html.escape(str(row['year_label']))} &nbsp;|&nbsp;
                <strong>Disclosed Package:</strong> {html.escape(pkg_txt)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Official Eligibility KPI Row
    render_section_title("1. Academic Eligibility (Official Minimum Criteria)")
    e1, e2, e3, e4 = st.columns(4)
    with e1:
        val = f"{row['min_cgpa']:.2f} / 10" if pd.notna(row["min_cgpa"]) else "Not Specified"
        render_kpi_card("Minimum CGPA", val, "Official Requirement", "navy")
    with e2:
        tenth = f"{row['min_tenth_pct']:.0f}%" if pd.notna(row["min_tenth_pct"]) else "N/A"
        twelfth = f"{row['min_twelfth_pct']:.0f}%" if pd.notna(row["min_twelfth_pct"]) else "N/A"
        render_kpi_card("10th / 12th Minimum", f"{tenth} / {twelfth}", "Where applicable", "royal")
    with e3:
        bl = row["max_active_backlogs"]
        bl_str = "0 (None Allowed)" if bl == 0 else (f"Max {int(bl)} Active" if pd.notna(bl) else "Not Specified")
        render_kpi_card("Active Backlogs", bl_str, "At time of application", "sky")
    with e4:
        render_kpi_card("Graduation Year", str(row["graduation_years"] or "Not Specified"), "Eligible batch", "success")

    st.markdown(
        f"""
        <div class="cp-card">
            <div style="margin-bottom:0.4rem;"><span class="cp-badge cp-badge-success">Official Requirement</span> &nbsp;<strong>Eligible Departments:</strong></div>
            <div>{render_chip_list(str(row['eligible_departments'] or ''))}</div>
            <p style="margin-top:0.6rem;margin-bottom:0;"><strong>Official Note:</strong> {html.escape(str(row['official_cutoff_note'] or 'No additional official note provided.'))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Technical Requirements
    render_section_title("2. Technical Requirements & Relevant Subjects")
    t1, t2 = st.columns(2)
    with t1:
        st.markdown(
            f"""
            <div class="cp-card">
                <h3>Required Programming Languages</h3>
                <div>{render_chip_list(str(row['required_languages'] or ''))}</div>
                <h3 style="margin-top:0.9rem;">Core Technical Skills</h3>
                <div>{render_chip_list(str(row['required_skills'] or ''))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with t2:
        st.markdown(
            f"""
            <div class="cp-card">
                <h3>Preferred Tools &amp; Technologies</h3>
                <div>{render_chip_list(str(row['preferred_tools'] or ''), alt=True)}</div>
                <h3 style="margin-top:0.9rem;">Relevant Academic Subjects</h3>
                <div>{render_chip_list(str(row['relevant_subjects'] or ''), alt=True)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Selection Process
    render_section_title("3. Selection Process & Interview Rounds")
    rounds = [r.strip() for r in str(row["selection_rounds"] or "").split("|") if r.strip()]
    round_html = "".join(
        f'<div class="cp-round"><span style="color:#1D63B8;margin-right:0.4rem;">{idx}.</span>{html.escape(r)}</div>'
        for idx, r in enumerate(rounds, 1)
    )
    st.markdown(f'<div class="cp-card">{round_html}</div>', unsafe_allow_html=True, )

    # Cutoff Separation: Official vs Historical vs Unavailable
    render_section_title("4. Cutoff Information — Official vs Historical Data")
    src = str(row["historical_cutoff_source"] or "Not Disclosed")
    hist_cgpa = row["historical_cutoff_cgpa"]
    hist_val = f"{hist_cgpa:.2f} / 10" if pd.notna(hist_cgpa) else "Not Disclosed / Unavailable"
    prev_sh = int(row["prev_shortlisted_count"]) if pd.notna(row["prev_shortlisted_count"]) else None
    prev_sel = int(row["prev_selected_count"]) if pd.notna(row["prev_selected_count"]) else None

    c_off, c_his = st.columns(2)
    with c_off:
        st.markdown(
            f"""
            <div class="cp-card" style="border-left:4px solid #0E7A5F;">
                <div style="margin-bottom:0.35rem;">{status_badge_html('Official Requirement')}</div>
                <h3>Official Minimum Eligibility Cutoff</h3>
                <div style="font-size:1.35rem;font-weight:800;color:#0B2545;margin:0.3rem 0;">
                    {f"{row['min_cgpa']:.2f} CGPA" if pd.notna(row['min_cgpa']) else "Not Specified"}
                </div>
                <p style="margin-bottom:0;">{html.escape(str(row['official_cutoff_note'] or 'Standard minimum eligibility criteria defined for the drive.'))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c_his:
        border_col = "#1D63B8" if src == "Historical Shortlist" else ("#D97706" if src == "Estimated / Unverified" else "#64748B")
        st.markdown(
            f"""
            <div class="cp-card" style="border-left:4px solid {border_col};">
                <div style="margin-bottom:0.35rem;">{status_badge_html(src)}</div>
                <h3>Historical Shortlisting Cutoff (Non-Official)</h3>
                <div style="font-size:1.35rem;font-weight:800;color:#0B2545;margin:0.3rem 0;">
                    {html.escape(hist_val)}
                </div>
                <p>{html.escape(str(row['historical_cutoff_note'] or 'No historical shortlisting cutoff disclosed.'))}</p>
                <div style="font-size:0.80rem;color:#475569;">
                    <strong>Previous Drive Snapshot (Demo):</strong>
                    Shortlisted: <strong>{prev_sh if prev_sh is not None else 'N/A'}</strong> &nbsp;|&nbsp;
                    Selected: <strong>{prev_sel if prev_sel is not None else 'N/A'}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Full comparison table across all companies (latest/active/upcoming drives)
    render_section_title("Quick Comparison — All Companies Eligibility Summary")
    latest_df = drives_df.drop_duplicates(subset=["company_name", "job_role"]).copy()
    latest_df["hist_display"] = latest_df.apply(
        lambda r: f"{r['historical_cutoff_cgpa']:.2f} ({r['historical_cutoff_source']})"
        if pd.notna(r["historical_cutoff_cgpa"])
        else str(r["historical_cutoff_source"]),
        axis=1,
    )
    st.dataframe(
        latest_df[
            ["company_name", "industry", "job_role", "eligible_departments", "min_cgpa", "max_active_backlogs", "hist_display", "status"]
        ].rename(
            columns={
                "company_name": "Company",
                "industry": "Industry",
                "job_role": "Job Role",
                "eligible_departments": "Eligible Depts",
                "min_cgpa": "Official Min CGPA",
                "max_active_backlogs": "Max Backlogs",
                "hist_display": "Historical Cutoff & Source",
                "status": "Status",
            }
        ),
        width="stretch",
        hide_index=True,
    )
