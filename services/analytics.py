"""Dynamic Pandas analytics computed strictly from SQLite records.

Privacy guarantee: No function in this module exposes individual student names,
emails, USNs, or confidential identifiers to public-facing views.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from db.database import get_connection


def _read_sql(sql: str, params: tuple[Any, ...] = (), db_path: Path | None = None) -> pd.DataFrame:
    conn = get_connection(db_path)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def _safe_stats(series: pd.Series) -> dict[str, float]:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return {"avg": 0.0, "median": 0.0, "highest": 0.0, "lowest": 0.0}
    return {
        "avg": round(float(clean.mean()), 2),
        "median": round(float(clean.median()), 2),
        "highest": round(float(clean.max()), 2),
        "lowest": round(float(clean.min()), 2),
    }


def get_overview_metrics(year_label: str | None = None, db_path: Path | None = None) -> dict[str, Any]:
    """Return top-level placement KPIs for the selected academic year (or all years)."""
    yr_filter = "AND ay.year_label = ?" if year_label and year_label != "All Years" else ""
    params = (year_label,) if year_label and year_label != "All Years" else ()

    students_df = _read_sql(
        f"""
        SELECT s.id, s.placement_status, d.code AS dept_code, ay.year_label
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = s.academic_year_id
        WHERE 1=1 {yr_filter}
        """,
        params,
        db_path=db_path,
    )
    offers_df = _read_sql(
        f"""
        SELECT o.id, o.student_id, o.company_id, o.package_lpa, o.job_role, ay.year_label
        FROM offers o
        JOIN academic_years ay ON ay.id = o.academic_year_id
        WHERE 1=1 {yr_filter}
        """,
        params,
        db_path=db_path,
    )
    companies_df = _read_sql(
        f"""
        SELECT DISTINCT pd.company_id
        FROM placement_drives pd
        JOIN academic_years ay ON ay.id = pd.academic_year_id
        WHERE 1=1 {yr_filter}
        """,
        params,
        db_path=db_path,
    )

    total_students = int(len(students_df))
    total_placed = int((students_df["placement_status"] == "Placed").sum()) if not students_df.empty else 0
    total_unplaced = int((students_df["placement_status"] == "Unplaced").sum()) if not students_df.empty else 0
    total_higher = int((students_df["placement_status"] == "Higher Studies").sum()) if not students_df.empty else 0
    placement_pct = round((total_placed / total_students) * 100.0, 1) if total_students else 0.0

    recruiting_ids = set(companies_df["company_id"].tolist()) if not companies_df.empty else set()
    offer_company_ids = set(offers_df["company_id"].tolist()) if not offers_df.empty else set()
    total_companies = len(recruiting_ids | offer_company_ids)
    total_offers = int(len(offers_df))
    pkg = _safe_stats(offers_df["package_lpa"] if not offers_df.empty else pd.Series(dtype=float))

    return {
        "total_students": total_students,
        "total_placed": total_placed,
        "total_unplaced": total_unplaced,
        "total_higher_studies": total_higher,
        "placement_pct": placement_pct,
        "total_companies": total_companies,
        "total_offers": total_offers,
        "avg_package": pkg["avg"],
        "median_package": pkg["median"],
        "highest_package": pkg["highest"],
        "lowest_package": pkg["lowest"],
    }


def get_placement_status_distribution(year_label: str | None = None, db_path: Path | None = None) -> pd.DataFrame:
    yr_filter = "AND ay.year_label = ?" if year_label and year_label != "All Years" else ""
    params = (year_label,) if year_label and year_label != "All Years" else ()
    return _read_sql(
        f"""
        SELECT s.placement_status AS status, COUNT(*) AS student_count
        FROM students s
        JOIN academic_years ay ON ay.id = s.academic_year_id
        WHERE 1=1 {yr_filter}
        GROUP BY s.placement_status
        ORDER BY student_count DESC
        """,
        params,
        db_path=db_path,
    )


def get_yearly_trends(department_code: str | None = None, db_path: Path | None = None) -> pd.DataFrame:
    dept_filter = "AND d.code = ?" if department_code and department_code != "All Departments" else ""
    params = (department_code,) if department_code and department_code != "All Departments" else ()

    s_df = _read_sql(
        f"""
        SELECT ay.year_label, ay.start_year, s.placement_status
        FROM students s
        JOIN academic_years ay ON ay.id = s.academic_year_id
        JOIN departments d ON d.id = s.department_id
        WHERE 1=1 {dept_filter}
        """,
        params,
        db_path=db_path,
    )
    o_df = _read_sql(
        f"""
        SELECT ay.year_label, o.company_id, o.package_lpa
        FROM offers o
        JOIN academic_years ay ON ay.id = o.academic_year_id
        JOIN students s ON s.id = o.student_id
        JOIN departments d ON d.id = s.department_id
        WHERE 1=1 {dept_filter}
        """,
        params,
        db_path=db_path,
    )
    years_df = _read_sql("SELECT year_label, start_year FROM academic_years ORDER BY start_year ASC", db_path=db_path)

    rows = []
    for _, yr in years_df.iterrows():
        yl = yr["year_label"]
        sy = s_df[s_df["year_label"] == yl] if not s_df.empty else pd.DataFrame()
        oy = o_df[o_df["year_label"] == yl] if not o_df.empty else pd.DataFrame()
        total = int(len(sy))
        placed = int((sy["placement_status"] == "Placed").sum()) if not sy.empty else 0
        pct = round((placed / total) * 100.0, 1) if total else 0.0
        stats = _safe_stats(oy["package_lpa"] if not oy.empty else pd.Series(dtype=float))
        rows.append(
            {
                "year_label": yl,
                "total_students": total,
                "placed_students": placed,
                "unplaced_students": int((sy["placement_status"] == "Unplaced").sum()) if not sy.empty else 0,
                "placement_pct": pct,
                "total_offers": int(len(oy)),
                "recruiting_companies": int(oy["company_id"].nunique()) if not oy.empty else 0,
                "avg_package": stats["avg"],
                "median_package": stats["median"],
                "highest_package": stats["highest"],
            }
        )
    return pd.DataFrame(rows)


def get_department_summary(year_label: str | None = None, db_path: Path | None = None) -> pd.DataFrame:
    """Aggregate placement stats for all eight departments."""
    yr_filter = "AND ay.year_label = ?" if year_label and year_label != "All Years" else ""
    params = (year_label,) if year_label and year_label != "All Years" else ()

    depts_df = _read_sql("SELECT id, code, name, description FROM departments ORDER BY id", db_path=db_path)
    s_df = _read_sql(
        f"""
        SELECT s.id, d.code AS dept_code, s.placement_status
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = s.academic_year_id
        WHERE 1=1 {yr_filter}
        """,
        params,
        db_path=db_path,
    )
    o_df = _read_sql(
        f"""
        SELECT o.id, d.code AS dept_code, o.company_id, o.package_lpa
        FROM offers o
        JOIN students s ON s.id = o.student_id
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = o.academic_year_id
        WHERE 1=1 {yr_filter}
        """,
        params,
        db_path=db_path,
    )

    rows = []
    for _, dept in depts_df.iterrows():
        code = dept["code"]
        sd = s_df[s_df["dept_code"] == code] if not s_df.empty else pd.DataFrame()
        od = o_df[o_df["dept_code"] == code] if not o_df.empty else pd.DataFrame()
        total = int(len(sd))
        placed = int((sd["placement_status"] == "Placed").sum()) if not sd.empty else 0
        unplaced = int((sd["placement_status"] == "Unplaced").sum()) if not sd.empty else 0
        higher = int((sd["placement_status"] == "Higher Studies").sum()) if not sd.empty else 0
        pct = round((placed / total) * 100.0, 1) if total else 0.0
        stats = _safe_stats(od["package_lpa"] if not od.empty else pd.Series(dtype=float))
        rows.append(
            {
                "dept_code": code,
                "dept_name": dept["name"],
                "description": dept["description"],
                "total_students": total,
                "placed_students": placed,
                "unplaced_students": unplaced,
                "higher_studies": higher,
                "placement_pct": pct,
                "recruiting_companies": int(od["company_id"].nunique()) if not od.empty else 0,
                "total_offers": int(len(od)),
                "avg_package": stats["avg"],
                "median_package": stats["median"],
                "highest_package": stats["highest"],
            }
        )
    return pd.DataFrame(rows)


def get_top_companies(year_label: str | None = None, limit: int = 12, db_path: Path | None = None) -> pd.DataFrame:
    yr_filter = "AND ay.year_label = ?" if year_label and year_label != "All Years" else ""
    params = (year_label,) if year_label and year_label != "All Years" else ()

    df = _read_sql(
        f"""
        SELECT
            c.id AS company_id,
            c.name AS company_name,
            c.industry,
            c.tier,
            COUNT(o.id) AS offers_count,
            COUNT(DISTINCT o.student_id) AS students_selected,
            ROUND(AVG(o.package_lpa), 2) AS avg_package,
            ROUND(MAX(o.package_lpa), 2) AS highest_package,
            ROUND(MIN(o.package_lpa), 2) AS lowest_package
        FROM companies c
        LEFT JOIN offers o ON o.company_id = c.id
        LEFT JOIN academic_years ay ON ay.id = o.academic_year_id
        WHERE o.id IS NOT NULL {yr_filter}
        GROUP BY c.id, c.name, c.industry, c.tier
        ORDER BY students_selected DESC, avg_package DESC
        LIMIT {int(limit)}
        """,
        params,
        db_path=db_path,
    )
    if df.empty:
        return df

    # Median per company computed in pandas
    raw_offers = _read_sql(
        f"""
        SELECT o.company_id, o.package_lpa
        FROM offers o
        JOIN academic_years ay ON ay.id = o.academic_year_id
        WHERE 1=1 {yr_filter}
        """,
        params,
        db_path=db_path,
    )
    medians = raw_offers.groupby("company_id")["package_lpa"].median().round(2).to_dict()
    df["median_package"] = df["company_id"].map(medians).fillna(0.0)
    return df


def get_skill_filter_options(db_path: Path | None = None) -> dict[str, list[str]]:
    roles = _read_sql("SELECT DISTINCT job_role FROM offers ORDER BY job_role", db_path=db_path)["job_role"].tolist()
    comps = _read_sql(
        "SELECT DISTINCT c.name FROM companies c JOIN offers o ON o.company_id = c.id ORDER BY c.name",
        db_path=db_path,
    )["name"].tolist()
    depts = _read_sql("SELECT code FROM departments ORDER BY id", db_path=db_path)["code"].tolist()
    years = _read_sql("SELECT year_label FROM academic_years ORDER BY start_year DESC", db_path=db_path)["year_label"].tolist()
    return {
        "departments": ["All Departments"] + depts,
        "years": ["All Years"] + years,
        "roles": ["All Job Roles"] + roles,
        "companies": ["All Companies"] + comps,
    }


def get_skill_analytics(
    department_code: str | None = None,
    year_label: str | None = None,
    job_role: str | None = None,
    company_name: str | None = None,
    db_path: Path | None = None,
) -> tuple[pd.DataFrame, int]:
    """Return skill counts and % of matching placed students possessing each skill.

    Returns (dataframe, total_matching_placed_students).
    """
    clauses = ["s.placement_status = 'Placed'"]
    params: list[Any] = []
    if department_code and department_code != "All Departments":
        clauses.append("d.code = ?")
        params.append(department_code)
    if year_label and year_label != "All Years":
        clauses.append("ay.year_label = ?")
        params.append(year_label)

    need_offer_join = (job_role and job_role != "All Job Roles") or (company_name and company_name != "All Companies")
    offer_join = ""
    if need_offer_join:
        offer_join = """
            JOIN offers o ON o.student_id = s.id
            JOIN companies c ON c.id = o.company_id
        """
        if job_role and job_role != "All Job Roles":
            clauses.append("o.job_role = ?")
            params.append(job_role)
        if company_name and company_name != "All Companies":
            clauses.append("c.name = ?")
            params.append(company_name)

    where_sql = " AND ".join(clauses)

    base_df = _read_sql(
        f"""
        SELECT DISTINCT s.id AS student_id
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = s.academic_year_id
        {offer_join}
        WHERE {where_sql}
        """,
        tuple(params),
        db_path=db_path,
    )
    total_matching = int(len(base_df))
    if total_matching == 0:
        return pd.DataFrame(columns=["skill_name", "category", "student_count", "pct_placed"]), 0

    skills_df = _read_sql(
        f"""
        SELECT
            sk.name AS skill_name,
            sk.category,
            COUNT(DISTINCT s.id) AS student_count
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = s.academic_year_id
        {offer_join}
        JOIN student_skills ss ON ss.student_id = s.id
        JOIN skills sk ON sk.id = ss.skill_id
        WHERE {where_sql}
        GROUP BY sk.id, sk.name, sk.category
        ORDER BY student_count DESC, sk.name ASC
        """,
        tuple(params),
        db_path=db_path,
    )
    skills_df["pct_placed"] = (skills_df["student_count"] / total_matching * 100.0).round(1)
    return skills_df, total_matching


def get_role_skill_matrix(department_code: str | None = None, db_path: Path | None = None) -> pd.DataFrame:
    """Return top recorded skills mapped to each job role (anonymized aggregate)."""
    dept_filter = "AND d.code = ?" if department_code and department_code != "All Departments" else ""
    params = (department_code,) if department_code and department_code != "All Departments" else ()
    df = _read_sql(
        f"""
        SELECT
            o.job_role,
            sk.name AS skill_name,
            sk.category,
            COUNT(DISTINCT o.student_id) AS students_with_skill
        FROM offers o
        JOIN students s ON s.id = o.student_id
        JOIN departments d ON d.id = s.department_id
        JOIN student_skills ss ON ss.student_id = s.id
        JOIN skills sk ON sk.id = ss.skill_id
        WHERE 1=1 {dept_filter}
        GROUP BY o.job_role, sk.name, sk.category
        ORDER BY o.job_role, students_with_skill DESC
        """,
        params,
        db_path=db_path,
    )
    return df


def get_department_skill_heatmap(db_path: Path | None = None) -> pd.DataFrame:
    """Pivot table: % of placed students per department holding the top overall skills."""
    df = _read_sql(
        """
        SELECT
            d.code AS dept_code,
            s.id AS student_id,
            sk.name AS skill_name
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN student_skills ss ON ss.student_id = s.id
        JOIN skills sk ON sk.id = ss.skill_id
        WHERE s.placement_status = 'Placed'
        """,
        db_path=db_path,
    )
    totals = _read_sql(
        """
        SELECT d.code AS dept_code, COUNT(*) AS placed_total
        FROM students s
        JOIN departments d ON d.id = s.department_id
        WHERE s.placement_status = 'Placed'
        GROUP BY d.code
        """,
        db_path=db_path,
    ).set_index("dept_code")["placed_total"].to_dict()

    if df.empty:
        return pd.DataFrame()

    top_skills = df.groupby("skill_name")["student_id"].nunique().sort_values(ascending=False).head(16).index.tolist()
    sub = df[df["skill_name"].isin(top_skills)]
    piv = sub.pivot_table(index="dept_code", columns="skill_name", values="student_id", aggfunc="nunique", fill_value=0).astype(float)
    for dept in piv.index:
        denom = totals.get(dept, 1)
        piv.loc[dept] = (piv.loc[dept] / denom * 100.0).round(1)
    return piv


def get_company_detail_insights(company_name: str, db_path: Path | None = None) -> dict[str, Any]:
    """Return full aggregated placement insights for a selected company (no PII)."""
    comp_df = _read_sql(
        "SELECT id, name, industry, description, headquarters, website, tier FROM companies WHERE name = ?",
        (company_name,),
        db_path=db_path,
    )
    if comp_df.empty:
        return {}
    comp = comp_df.iloc[0].to_dict()
    cid = int(comp["id"])

    offers_df = _read_sql(
        """
        SELECT
            o.id, o.student_id, d.code AS dept_code, ay.year_label,
            o.job_role, o.package_lpa, o.offer_status, o.offer_date
        FROM offers o
        JOIN students s ON s.id = o.student_id
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = o.academic_year_id
        WHERE o.company_id = ?
        ORDER BY ay.start_year ASC, o.package_lpa DESC
        """,
        (cid,),
        db_path=db_path,
    )

    drives_df = _read_sql(
        """
        SELECT
            pd.id AS drive_id, ay.year_label, pd.job_role, pd.job_location,
            pd.package_min_lpa, pd.package_max_lpa, pd.package_disclosed,
            pd.drive_date, pd.status, pd.selection_rounds, pd.vacancies
        FROM placement_drives pd
        JOIN academic_years ay ON ay.id = pd.academic_year_id
        WHERE pd.company_id = ?
        ORDER BY ay.start_year DESC, pd.drive_date DESC
        """,
        (cid,),
        db_path=db_path,
    )

    skills_df, total_selected = get_skill_analytics(company_name=company_name, db_path=db_path)

    pkg = _safe_stats(offers_df["package_lpa"] if not offers_df.empty else pd.Series(dtype=float))
    depts = sorted(offers_df["dept_code"].unique().tolist()) if not offers_df.empty else []
    roles = sorted(offers_df["job_role"].unique().tolist()) if not offers_df.empty else []

    history_df = pd.DataFrame()
    if not offers_df.empty:
        history_df = (
            offers_df.groupby("year_label", as_index=False)
            .agg(
                students_selected=("student_id", "nunique"),
                offers_count=("id", "count"),
                avg_package=("package_lpa", "mean"),
                median_package=("package_lpa", "median"),
                highest_package=("package_lpa", "max"),
            )
            .sort_values("year_label")
        )
        for col in ["avg_package", "median_package", "highest_package"]:
            history_df[col] = history_df[col].round(2)

    return {
        "profile": comp,
        "students_selected": int(offers_df["student_id"].nunique()) if not offers_df.empty else 0,
        "offers_count": int(len(offers_df)),
        "departments": depts,
        "job_roles": roles,
        "pkg_stats": pkg,
        "history": history_df,
        "skills": skills_df,
        "skill_denominator": total_selected,
        "drives": drives_df,
        "dept_breakdown": (
            offers_df.groupby("dept_code", as_index=False)
            .agg(offers=("id", "count"), avg_package=("package_lpa", "mean"))
            .assign(avg_package=lambda x: x["avg_package"].round(2))
            if not offers_df.empty
            else pd.DataFrame(columns=["dept_code", "offers", "avg_package"])
        ),
    }


def get_salary_analytics_df(year_label: str | None = None, db_path: Path | None = None) -> pd.DataFrame:
    """Anonymized salary dataset for box plots, histograms, and salary reports."""
    yr_filter = "AND ay.year_label = ?" if year_label and year_label != "All Years" else ""
    params = (year_label,) if year_label and year_label != "All Years" else ()
    return _read_sql(
        f"""
        SELECT
            d.code AS dept_code,
            d.name AS dept_name,
            ay.year_label,
            c.name AS company_name,
            c.industry,
            c.tier,
            o.job_role,
            o.package_lpa,
            o.offer_status
        FROM offers o
        JOIN students s ON s.id = o.student_id
        JOIN departments d ON d.id = s.department_id
        JOIN companies c ON c.id = o.company_id
        JOIN academic_years ay ON ay.id = o.academic_year_id
        WHERE 1=1 {yr_filter}
        ORDER BY ay.start_year DESC, o.package_lpa DESC
        """,
        params,
        db_path=db_path,
    )
