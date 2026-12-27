"""CSV and ReportLab PDF report generation for CampusPlacements."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import APP_TITLE, DEMO_DISCLAIMER, INSTITUTION_NAME
from db.repositories import list_drives_full
from services.analytics import (
    get_department_summary,
    get_overview_metrics,
    get_salary_analytics_df,
    get_skill_analytics,
    get_top_companies,
    get_yearly_trends,
)

NAVY = colors.HexColor("#0B2545")
ROYAL = colors.HexColor("#1D63B8")
ICE = colors.HexColor("#EAF2FB")
LIGHT_ROW = colors.HexColor("#F7FAFD")
BORDER = colors.HexColor("#CBD8E8")
MUTED = colors.HexColor("#5A6E85")


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def _footer_canvas(canvas, doc) -> None:
    canvas.saveState()
    w, _ = doc.pagesize
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(1.4 * cm, 1.3 * cm, w - 1.4 * cm, 1.3 * cm)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.setFillColor(colors.HexColor("#B45309"))
    canvas.drawString(1.4 * cm, 0.85 * cm, "DEMONSTRATION DATA — Synthetic records for academic presentation only.")
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(w - 1.4 * cm, 0.85 * cm, f"{APP_TITLE} | Page {doc.page}")
    canvas.restoreState()


def build_pdf_report(
    title: str,
    subtitle: str,
    kpi_items: list[tuple[str, str]] | None,
    tables: list[tuple[str, pd.DataFrame]],
    use_landscape: bool = False,
) -> bytes:
    """Render an institutional navy-themed PDF report and return bytes."""
    buf = BytesIO()
    pagesize = landscape(A4) if use_landscape else A4
    doc = SimpleDocTemplate(
        buf,
        pagesize=pagesize,
        leftMargin=1.4 * cm,
        rightMargin=1.4 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.8 * cm,
        title=title,
        author=APP_TITLE,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CPTitle", parent=styles["Heading1"], fontSize=18, textColor=NAVY, spaceAfter=4, fontName="Helvetica-Bold"
    )
    sub_style = ParagraphStyle(
        "CPSub", parent=styles["Normal"], fontSize=9.5, textColor=MUTED, spaceAfter=8
    )
    sec_style = ParagraphStyle(
        "CPSec", parent=styles["Heading2"], fontSize=12, textColor=ROYAL, spaceBefore=12, spaceAfter=6, fontName="Helvetica-Bold"
    )
    cell_style = ParagraphStyle(
        "CPCell", parent=styles["Normal"], fontSize=7.5, leading=9.5, textColor=colors.HexColor("#172B4D")
    )
    hdr_style = ParagraphStyle(
        "CPHdr", parent=styles["Normal"], fontSize=7.8, leading=9.5, textColor=colors.white, fontName="Helvetica-Bold"
    )
    disc_style = ParagraphStyle(
        "CPDisc", parent=styles["Normal"], fontSize=7.8, leading=10, textColor=colors.HexColor("#92400E"),
        backColor=colors.HexColor("#FEF3C7"), borderColor=colors.HexColor("#F59E0B"), borderWidth=0.6,
        borderPadding=6, spaceAfter=10,
    )

    usable_width = pagesize[0] - 2.8 * cm
    story: list[Any] = [
        Paragraph(f"{INSTITUTION_NAME}  |  {APP_TITLE}", sub_style),
        Paragraph(title, title_style),
        Paragraph(f"{subtitle}  •  Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}", sub_style),
        HRFlowable(width="100%", thickness=1.5, color=NAVY, spaceAfter=8),
        Paragraph(f"<b>NOTICE:</b> {DEMO_DISCLAIMER}", disc_style),
    ]

    if kpi_items:
        cols = min(4, len(kpi_items))
        rows = []
        for i in range(0, len(kpi_items), cols):
            chunk = kpi_items[i : i + cols]
            while len(chunk) < cols:
                chunk.append(("", ""))
            rows.append([
                Paragraph(
                    f"<font size='7' color='#5A6E85'>{lbl.upper()}</font><br/><font size='13' color='#0B2545'><b>{val}</b></font>",
                    cell_style,
                )
                if lbl
                else ""
                for lbl, val in chunk
            ])
        kt = Table(rows, colWidths=[usable_width / cols] * cols)
        kt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), ICE),
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(kt)
        story.append(Spacer(1, 10))

    for sec_title, df in tables:
        story.append(Paragraph(sec_title, sec_style))
        if df is None or df.empty:
            story.append(Paragraph("No matching records available for the selected filters.", sub_style))
            continue

        col_count = len(df.columns)
        col_w = usable_width / max(1, col_count)
        data = [[Paragraph(str(col).replace("_", " ").title(), hdr_style) for col in df.columns]]
        for _, r in df.head(200).iterrows():
            data.append([Paragraph(str("" if pd.isna(r[c]) else r[c]), cell_style) for c in df.columns])

        tbl = Table(data, colWidths=[col_w] * col_count, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_ROW]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(tbl)
        if len(df) > 200:
            story.append(Paragraph(f"Showing first 200 of {len(df)} rows. Download CSV for full dataset.", sub_style))

    doc.build(story, onFirstPage=_footer_canvas, onLaterPages=_footer_canvas)
    return buf.getvalue()


def generate_report_bundle(report_type: str, year_label: str = "All Years", department_code: str = "All Departments", db_path: Path | None = None) -> tuple[str, pd.DataFrame, bytes, bytes]:
    """Generate (base_filename, dataframe, csv_bytes, pdf_bytes) for any supported report."""
    slug_year = year_label.replace(" ", "_").replace("-", "_")

    if report_type == "Overall College Placement Report":
        m = get_overview_metrics(year_label, db_path=db_path)
        dept_df = get_department_summary(year_label, db_path=db_path)[
            ["dept_code", "dept_name", "total_students", "placed_students", "unplaced_students", "placement_pct", "recruiting_companies", "total_offers", "avg_package", "median_package", "highest_package"]
        ]
        trend_df = get_yearly_trends(db_path=db_path)
        kpis = [
            ("Graduating Students", str(m["total_students"])),
            ("Students Placed", str(m["total_placed"])),
            ("Placement Rate", f"{m['placement_pct']:.1f}%"),
            ("Recruiting Companies", str(m["total_companies"])),
            ("Total Offers", str(m["total_offers"])),
            ("Average Package", f"{m['avg_package']:.2f} LPA"),
            ("Median Package", f"{m['median_package']:.2f} LPA"),
            ("Highest Package", f"{m['highest_package']:.2f} LPA"),
        ]
        pdf = build_pdf_report(
            "Overall College Placement Report",
            f"Academic Cycle: {year_label}",
            kpis,
            [("Department-Wise Summary", dept_df), ("Year-Wise Trends", trend_df)],
            use_landscape=True,
        )
        return f"overall_placement_report_{slug_year}", dept_df, dataframe_to_csv_bytes(dept_df), pdf

    if report_type == "Department-Wise Placement Report":
        dept_df = get_department_summary(year_label, db_path=db_path)
        if department_code != "All Departments":
            dept_df = dept_df[dept_df["dept_code"] == department_code].copy()
        export_df = dept_df[
            ["dept_code", "dept_name", "total_students", "placed_students", "unplaced_students", "higher_studies", "placement_pct", "recruiting_companies", "total_offers", "avg_package", "median_package", "highest_package"]
        ]
        trends = get_yearly_trends(department_code=department_code, db_path=db_path)
        pdf = build_pdf_report(
            "Department-Wise Placement Report",
            f"Department: {department_code} | Academic Cycle: {year_label}",
            None,
            [("Department Statistics", export_df), ("Year-Wise Comparison", trends)],
            use_landscape=True,
        )
        slug_dept = department_code.replace(" ", "_").replace("&", "and")
        return f"department_report_{slug_dept}_{slug_year}", export_df, dataframe_to_csv_bytes(export_df), pdf

    if report_type == "Company-Wise Recruitment Report":
        comp_df = get_top_companies(year_label=year_label, limit=50, db_path=db_path)
        export_df = comp_df[
            ["company_name", "industry", "tier", "students_selected", "offers_count", "avg_package", "median_package", "highest_package"]
        ] if not comp_df.empty else comp_df
        pdf = build_pdf_report(
            "Company-Wise Recruitment Report",
            f"Academic Cycle: {year_label}",
            [("Recruiting Companies (with Offers)", str(len(export_df)))],
            [("Company Recruitment Summary", export_df)],
            use_landscape=True,
        )
        return f"company_recruitment_report_{slug_year}", export_df, dataframe_to_csv_bytes(export_df), pdf

    if report_type == "Skills Distribution Report":
        skills_df, total_placed = get_skill_analytics(department_code=department_code, year_label=year_label, db_path=db_path)
        pdf = build_pdf_report(
            "Skills Distribution Report (Placed Students)",
            f"Department: {department_code} | Academic Cycle: {year_label}",
            [("Matching Placed Students", str(total_placed)), ("Distinct Skills Recorded", str(len(skills_df)))],
            [("Recorded Skill Frequency & Share (%)", skills_df)],
            use_landscape=False,
        )
        slug_dept = department_code.replace(" ", "_").replace("&", "and")
        return f"skills_distribution_{slug_dept}_{slug_year}", skills_df, dataframe_to_csv_bytes(skills_df), pdf

    if report_type == "Salary Analytics Report":
        sal_df = get_salary_analytics_df(year_label=year_label, db_path=db_path)
        if department_code != "All Departments" and not sal_df.empty:
            sal_df = sal_df[sal_df["dept_code"] == department_code].copy()
        summary = (
            sal_df.groupby("dept_code", as_index=False)
            .agg(
                offers=("package_lpa", "count"),
                avg_lpa=("package_lpa", "mean"),
                median_lpa=("package_lpa", "median"),
                min_lpa=("package_lpa", "min"),
                max_lpa=("package_lpa", "max"),
            )
            .round(2)
            if not sal_df.empty
            else pd.DataFrame()
        )
        pdf = build_pdf_report(
            "Salary Analytics Report (Anonymized)",
            f"Department: {department_code} | Academic Cycle: {year_label} | Values in INR LPA",
            [
                ("Total Offers", str(len(sal_df))),
                ("Average LPA", f"{sal_df['package_lpa'].mean():.2f}" if not sal_df.empty else "0.00"),
                ("Median LPA", f"{sal_df['package_lpa'].median():.2f}" if not sal_df.empty else "0.00"),
                ("Highest LPA", f"{sal_df['package_lpa'].max():.2f}" if not sal_df.empty else "0.00"),
            ],
            [("Department Salary Summary (LPA)", summary), ("Anonymized Offer Records", sal_df.head(60))],
            use_landscape=True,
        )
        return f"salary_analytics_{slug_year}", sal_df, dataframe_to_csv_bytes(sal_df), pdf

    # Upcoming Recruitment Schedule
    drives_df = list_drives_full(db_path=db_path)
    sched_df = drives_df[drives_df["status"].isin(["Active", "Upcoming"])].copy() if not drives_df.empty else drives_df
    if not sched_df.empty:
        sched_df["package_range"] = sched_df.apply(
            lambda r: f"{r['package_min_lpa']:.1f}–{r['package_max_lpa']:.1f} LPA"
            if int(r["package_disclosed"] or 0) == 1 and pd.notna(r["package_min_lpa"])
            else "Not Disclosed",
            axis=1,
        )
        export_df = sched_df[
            ["company_name", "industry", "job_role", "eligible_departments", "min_cgpa", "package_range", "app_deadline", "drive_date", "vacancies", "status"]
        ]
    else:
        export_df = pd.DataFrame()
    pdf = build_pdf_report(
        "Upcoming & Active Recruitment Schedule",
        "Current Cycle — Official eligibility vs disclosed compensation clearly labeled",
        [("Active / Upcoming Drives", str(len(export_df)))],
        [("Scheduled Recruitment Drives", export_df)],
        use_landscape=True,
    )
    return "upcoming_recruitment_schedule", export_df, dataframe_to_csv_bytes(export_df), pdf
