"""Reports & Downloads page (CSV and ReportLab PDF)."""

from __future__ import annotations

import streamlit as st

from db.repositories import list_academic_years, list_departments
from services.reports import generate_report_bundle
from ui.components import render_page_header, render_section_title

REPORT_TYPES = [
    "Overall College Placement Report",
    "Department-Wise Placement Report",
    "Company-Wise Recruitment Report",
    "Skills Distribution Report",
    "Salary Analytics Report",
    "Upcoming Recruitment Schedule",
]


def render() -> None:
    render_page_header(
        "Reports & Downloads",
        "Generate and export transparent placement analytics, skill distributions, salary benchmarks, and upcoming recruitment schedules in CSV and institutional PDF formats.",
    )

    years_df = list_academic_years()
    depts_df = list_departments()

    c1, c2, c3 = st.columns([2.0, 1.1, 1.2])
    with c1:
        report_type = st.selectbox("Select Report Type", REPORT_TYPES, key="rep_type")
    with c2:
        year_disabled = report_type == "Upcoming Recruitment Schedule"
        year_label = st.selectbox(
            "Academic Year",
            ["All Years"] + years_df["year_label"].tolist(),
            disabled=year_disabled,
            key="rep_year",
        )
    with c3:
        dept_disabled = report_type in {
            "Overall College Placement Report",
            "Company-Wise Recruitment Report",
            "Upcoming Recruitment Schedule",
        }
        dept_code = st.selectbox(
            "Department",
            ["All Departments"] + depts_df["code"].tolist(),
            disabled=dept_disabled,
            key="rep_dept",
        )

    try:
        base_name, df, csv_bytes, pdf_bytes = generate_report_bundle(
            report_type=report_type,
            year_label=year_label,
            department_code=dept_code,
        )
    except Exception as exc:
        st.error(f"Could not generate report: {exc}")
        return

    render_section_title(f"Preview: {report_type}")
    d1, d2, d3 = st.columns([1.2, 1.2, 2.6])
    with d1:
        st.download_button(
            label="⬇ Download CSV",
            data=csv_bytes,
            file_name=f"{base_name}.csv",
            mime="text/csv",
            width="stretch",
        )
    with d2:
        st.download_button(
            label="⬇ Download PDF Report",
            data=pdf_bytes,
            file_name=f"{base_name}.pdf",
            mime="application/pdf",
            type="primary",
            width="stretch",
        )
    with d3:
        st.caption(f"Records in export: **{len(df)}** row(s) • All exports are clearly labeled **DEMONSTRATION DATA** and exclude personal student identifiers.")

    if df.empty:
        st.info("No rows match the selected filters.")
    else:
        st.dataframe(df, width="stretch", hide_index=True)

    render_section_title("Available Report Catalogue")
    catalogue = [
        ("Overall College Placement Report", "Executive KPIs, all-department summary, and multi-year trends."),
        ("Department-Wise Placement Report", "Detailed placement counts, percentages, and salary benchmarks per department."),
        ("Company-Wise Recruitment Report", "Recruiter hiring volume, tiers, average, median, and highest packages."),
        ("Skills Distribution Report", "Recorded skills prevalence (%) among placed students."),
        ("Salary Analytics Report", "Anonymized offer distribution and department salary summary (INR LPA)."),
        ("Upcoming Recruitment Schedule", "Active and upcoming drives with eligibility, deadlines, and compensation disclosures."),
    ]
    cols = st.columns(2)
    for i, (rname, desc) in enumerate(catalogue):
        with cols[i % 2]:
            st.markdown(
                f"""
                <div class="cp-card" style="padding:0.85rem 1.05rem;margin-bottom:0.65rem;">
                    <strong style="color:#0B2545;">{rname}</strong>
                    <p style="margin:0.25rem 0 0 0;">{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
