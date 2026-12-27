"""CRUD repository functions with validation and duplicate prevention."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from db.database import db_session, get_connection
from services.validation import (
    validate_cgpa,
    validate_date_order,
    validate_email,
    validate_non_empty,
    validate_non_negative_int,
    validate_package,
    validate_percentage,
    validate_usn,
)


def _query_df(sql: str, params: tuple[Any, ...] = (), db_path: Path | None = None) -> pd.DataFrame:
    conn = get_connection(db_path)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Lookups
# ---------------------------------------------------------------------------
def list_departments(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df("SELECT id, code, name, description FROM departments ORDER BY id", db_path=db_path)


def list_academic_years(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df("SELECT id, year_label, start_year, end_year, is_current FROM academic_years ORDER BY start_year DESC", db_path=db_path)


def list_skills(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df("SELECT id, name, category, description FROM skills ORDER BY category, name", db_path=db_path)


def list_companies(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df(
        "SELECT id, name, industry, description, headquarters, website, tier, is_demo FROM companies ORDER BY name",
        db_path=db_path,
    )


def list_announcements(active_only: bool = True, db_path: Path | None = None) -> pd.DataFrame:
    where = "WHERE is_active = 1" if active_only else ""
    return _query_df(
        f"SELECT id, title, category, content, published_date, is_active FROM announcements {where} ORDER BY published_date DESC, id DESC",
        db_path=db_path,
    )


def list_career_guidance(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df("SELECT * FROM career_guidance ORDER BY department_code, target_role", db_path=db_path)


# ---------------------------------------------------------------------------
# Students (ADMIN ONLY — never rendered on public views!)
# ---------------------------------------------------------------------------
def list_students_admin(
    department_code: str | None = None,
    year_label: str | None = None,
    search: str | None = None,
    db_path: Path | None = None,
) -> pd.DataFrame:
    clauses = []
    params: list[Any] = []
    if department_code and department_code != "All":
        clauses.append("d.code = ?")
        params.append(department_code)
    if year_label and year_label != "All":
        clauses.append("ay.year_label = ?")
        params.append(year_label)
    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append("(s.usn LIKE ? OR s.full_name LIKE ? OR s.email LIKE ?)")
        params.extend([like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT
            s.id, s.usn, s.full_name, s.email,
            d.code AS dept_code, d.name AS dept_name, s.department_id,
            ay.year_label, s.academic_year_id,
            s.cgpa, s.tenth_pct, s.twelfth_pct, s.active_backlogs,
            s.is_eligible, s.placement_status, s.is_demo,
            COALESCE((
                SELECT GROUP_CONCAT(sk.name, ', ')
                FROM student_skills ss
                JOIN skills sk ON sk.id = ss.skill_id
                WHERE ss.student_id = s.id
            ), '') AS skills_list
        FROM students s
        JOIN departments d ON d.id = s.department_id
        JOIN academic_years ay ON ay.id = s.academic_year_id
        {where}
        ORDER BY ay.start_year DESC, d.code, s.usn
    """
    return _query_df(sql, tuple(params), db_path=db_path)


def add_student(
    usn: str,
    full_name: str,
    email: str,
    department_id: int,
    academic_year_id: int,
    cgpa: float,
    tenth_pct: float | None,
    twelfth_pct: float | None,
    active_backlogs: int,
    is_eligible: bool,
    placement_status: str,
    db_path: Path | None = None,
) -> int:
    clean_usn = validate_usn(usn)
    clean_name = validate_non_empty(full_name, "Full Name")
    clean_email = validate_email(email)
    clean_cgpa = validate_cgpa(cgpa)
    clean_10 = validate_percentage(tenth_pct, "10th Percentage")
    clean_12 = validate_percentage(twelfth_pct, "12th Percentage")
    clean_bl = validate_non_negative_int(active_backlogs, "Active Backlogs")

    with db_session(db_path) as conn:
        dup = conn.execute(
            "SELECT id FROM students WHERE UPPER(usn) = ? OR LOWER(email) = ?",
            (clean_usn, clean_email),
        ).fetchone()
        if dup:
            raise ValueError("A student with this USN or email already exists.")
        cur = conn.execute(
            """
            INSERT INTO students (
                usn, full_name, email, department_id, academic_year_id,
                cgpa, tenth_pct, twelfth_pct, active_backlogs,
                is_eligible, placement_status, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                clean_usn, clean_name, clean_email, int(department_id), int(academic_year_id),
                clean_cgpa, clean_10, clean_12, clean_bl,
                1 if is_eligible else 0, placement_status,
            ),
        )
        return cur.lastrowid


def update_student(
    student_id: int,
    full_name: str,
    email: str,
    department_id: int,
    academic_year_id: int,
    cgpa: float,
    tenth_pct: float | None,
    twelfth_pct: float | None,
    active_backlogs: int,
    is_eligible: bool,
    placement_status: str,
    db_path: Path | None = None,
) -> None:
    clean_name = validate_non_empty(full_name, "Full Name")
    clean_email = validate_email(email)
    clean_cgpa = validate_cgpa(cgpa)
    clean_10 = validate_percentage(tenth_pct, "10th Percentage")
    clean_12 = validate_percentage(twelfth_pct, "12th Percentage")
    clean_bl = validate_non_negative_int(active_backlogs, "Active Backlogs")

    with db_session(db_path) as conn:
        dup = conn.execute(
            "SELECT id FROM students WHERE LOWER(email) = ? AND id != ?",
            (clean_email, int(student_id)),
        ).fetchone()
        if dup:
            raise ValueError("Another student already uses this email address.")
        conn.execute(
            """
            UPDATE students
            SET full_name = ?, email = ?, department_id = ?, academic_year_id = ?,
                cgpa = ?, tenth_pct = ?, twelfth_pct = ?, active_backlogs = ?,
                is_eligible = ?, placement_status = ?
            WHERE id = ?
            """,
            (
                clean_name, clean_email, int(department_id), int(academic_year_id),
                clean_cgpa, clean_10, clean_12, clean_bl,
                1 if is_eligible else 0, placement_status, int(student_id),
            ),
        )


def delete_student(student_id: int, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM students WHERE id = ?", (int(student_id),))


# ---------------------------------------------------------------------------
# Skills & Student Skills
# ---------------------------------------------------------------------------
def add_skill(name: str, category: str, description: str = "", db_path: Path | None = None) -> int:
    clean_name = validate_non_empty(name, "Skill Name")
    with db_session(db_path) as conn:
        dup = conn.execute("SELECT id FROM skills WHERE LOWER(name) = LOWER(?)", (clean_name,)).fetchone()
        if dup:
            raise ValueError(f"Skill '{clean_name}' already exists.")
        cur = conn.execute(
            "INSERT INTO skills (name, category, description) VALUES (?, ?, ?)",
            (clean_name, category, description.strip()),
        )
        return cur.lastrowid


def get_student_skills(student_id: int, db_path: Path | None = None) -> pd.DataFrame:
    return _query_df(
        """
        SELECT ss.id, ss.skill_id, sk.name, sk.category, ss.proficiency_level
        FROM student_skills ss
        JOIN skills sk ON sk.id = ss.skill_id
        WHERE ss.student_id = ?
        ORDER BY sk.category, sk.name
        """,
        (int(student_id),),
        db_path=db_path,
    )


def set_student_skills(student_id: int, skill_entries: list[tuple[int, str]], db_path: Path | None = None) -> None:
    """Replace a student's skills list with (skill_id, proficiency_level) pairs."""
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM student_skills WHERE student_id = ?", (int(student_id),))
        for sk_id, prof in skill_entries:
            conn.execute(
                "INSERT INTO student_skills (student_id, skill_id, proficiency_level) VALUES (?, ?, ?)",
                (int(student_id), int(sk_id), prof),
            )


# ---------------------------------------------------------------------------
# Companies
# ---------------------------------------------------------------------------
def add_company(
    name: str,
    industry: str,
    description: str,
    headquarters: str,
    website: str,
    tier: str,
    db_path: Path | None = None,
) -> int:
    clean_name = validate_non_empty(name, "Company Name")
    clean_ind = validate_non_empty(industry, "Industry")
    with db_session(db_path) as conn:
        dup = conn.execute("SELECT id FROM companies WHERE LOWER(name) = LOWER(?)", (clean_name,)).fetchone()
        if dup:
            raise ValueError(f"Company '{clean_name}' already exists.")
        cur = conn.execute(
            """
            INSERT INTO companies (name, industry, description, headquarters, website, tier, is_demo)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (clean_name, clean_ind, description.strip(), headquarters.strip(), website.strip(), tier),
        )
        return cur.lastrowid


def update_company(
    company_id: int,
    name: str,
    industry: str,
    description: str,
    headquarters: str,
    website: str,
    tier: str,
    db_path: Path | None = None,
) -> None:
    clean_name = validate_non_empty(name, "Company Name")
    clean_ind = validate_non_empty(industry, "Industry")
    with db_session(db_path) as conn:
        dup = conn.execute(
            "SELECT id FROM companies WHERE LOWER(name) = LOWER(?) AND id != ?",
            (clean_name, int(company_id)),
        ).fetchone()
        if dup:
            raise ValueError(f"Another company named '{clean_name}' already exists.")
        conn.execute(
            """
            UPDATE companies
            SET name = ?, industry = ?, description = ?, headquarters = ?, website = ?, tier = ?
            WHERE id = ?
            """,
            (clean_name, clean_ind, description.strip(), headquarters.strip(), website.strip(), tier, int(company_id)),
        )


def delete_company(company_id: int, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM companies WHERE id = ?", (int(company_id),))


# ---------------------------------------------------------------------------
# Placement Drives & Eligibility
# ---------------------------------------------------------------------------
def list_drives_full(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df(
        """
        SELECT
            pd.id AS drive_id,
            pd.company_id,
            c.name AS company_name,
            c.industry,
            c.description AS company_description,
            c.headquarters,
            c.tier,
            pd.academic_year_id,
            ay.year_label,
            pd.job_role,
            pd.job_location,
            pd.package_min_lpa,
            pd.package_max_lpa,
            pd.package_disclosed,
            pd.vacancies,
            pd.app_open_date,
            pd.app_deadline,
            pd.drive_date,
            pd.status,
            pd.selection_rounds,
            pd.drive_notes,
            ec.eligible_departments,
            ec.min_cgpa,
            ec.min_tenth_pct,
            ec.min_twelfth_pct,
            ec.max_active_backlogs,
            ec.backlog_history_allowed,
            ec.graduation_years,
            ec.required_languages,
            ec.required_skills,
            ec.preferred_tools,
            ec.relevant_subjects,
            ec.official_cutoff_note,
            ec.historical_cutoff_cgpa,
            ec.historical_cutoff_source,
            ec.historical_cutoff_note,
            ec.prev_shortlisted_count,
            ec.prev_selected_count
        FROM placement_drives pd
        JOIN companies c ON c.id = pd.company_id
        JOIN academic_years ay ON ay.id = pd.academic_year_id
        LEFT JOIN eligibility_criteria ec ON ec.drive_id = pd.id
        ORDER BY
            CASE pd.status WHEN 'Active' THEN 1 WHEN 'Upcoming' THEN 2 ELSE 3 END,
            pd.drive_date ASC
        """,
        db_path=db_path,
    )


def create_drive_with_eligibility(
    company_id: int,
    academic_year_id: int,
    job_role: str,
    job_location: str,
    package_disclosed: bool,
    package_min_lpa: float | None,
    package_max_lpa: float | None,
    vacancies: int | None,
    app_open_date: str | None,
    app_deadline: str | None,
    drive_date: str | None,
    status: str,
    selection_rounds: str,
    drive_notes: str,
    eligible_departments: list[str],
    min_cgpa: float | None,
    min_tenth_pct: float | None,
    min_twelfth_pct: float | None,
    max_active_backlogs: int | None,
    graduation_years: str,
    required_languages: str,
    required_skills: str,
    preferred_tools: str,
    relevant_subjects: str,
    official_cutoff_note: str,
    historical_cutoff_cgpa: float | None,
    historical_cutoff_source: str,
    historical_cutoff_note: str,
    db_path: Path | None = None,
) -> int:
    clean_role = validate_non_empty(job_role, "Job Role")
    if not eligible_departments:
        raise ValueError("Select at least one eligible department.")
    validate_date_order(app_open_date, app_deadline, "Application Open Date", "Application Deadline")
    validate_date_order(app_deadline, drive_date, "Application Deadline", "Recruitment Date")

    pmin = validate_package(package_min_lpa, "Minimum Package (LPA)", positive_required=False) if package_disclosed else None
    pmax = validate_package(package_max_lpa, "Maximum Package (LPA)", positive_required=False) if package_disclosed else None
    if pmin is not None and pmax is not None and pmax < pmin:
        raise ValueError("Maximum package cannot be less than minimum package.")

    clean_vac = validate_non_negative_int(vacancies, "Vacancies")
    clean_cgpa = validate_cgpa(min_cgpa, "Minimum CGPA", required=False)
    clean_10 = validate_percentage(min_tenth_pct, "Minimum 10th %")
    clean_12 = validate_percentage(min_twelfth_pct, "Minimum 12th %")
    clean_bl = validate_non_negative_int(max_active_backlogs, "Max Active Backlogs")
    clean_hist = validate_cgpa(historical_cutoff_cgpa, "Historical Cutoff CGPA", required=False)

    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO placement_drives (
                company_id, academic_year_id, job_role, job_location,
                package_min_lpa, package_max_lpa, package_disclosed, vacancies,
                app_open_date, app_deadline, drive_date, status, selection_rounds,
                drive_notes, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                int(company_id), int(academic_year_id), clean_role, job_location.strip() or "Bengaluru",
                pmin, pmax, 1 if package_disclosed else 0, clean_vac,
                app_open_date, app_deadline, drive_date, status,
                selection_rounds.strip() or "Aptitude Test|Technical Interview|HR Interview",
                drive_notes.strip(),
            ),
        )
        d_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO eligibility_criteria (
                drive_id, eligible_departments, min_cgpa, min_tenth_pct, min_twelfth_pct,
                max_active_backlogs, backlog_history_allowed, graduation_years,
                required_languages, required_skills, preferred_tools, relevant_subjects,
                official_cutoff_note, historical_cutoff_cgpa, historical_cutoff_source,
                historical_cutoff_note
            ) VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                d_id, ",".join(eligible_departments), clean_cgpa, clean_10, clean_12,
                clean_bl, graduation_years.strip() or "2026",
                required_languages.strip(), required_skills.strip(), preferred_tools.strip(),
                relevant_subjects.strip(), official_cutoff_note.strip(),
                clean_hist, historical_cutoff_source, historical_cutoff_note.strip(),
            ),
        )
        return d_id


def update_drive_schedule_and_status(
    drive_id: int,
    status: str,
    app_open_date: str | None,
    app_deadline: str | None,
    drive_date: str | None,
    vacancies: int | None,
    db_path: Path | None = None,
) -> None:
    validate_date_order(app_open_date, app_deadline, "Application Open Date", "Application Deadline")
    validate_date_order(app_deadline, drive_date, "Application Deadline", "Recruitment Date")
    clean_vac = validate_non_negative_int(vacancies, "Vacancies")
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE placement_drives
            SET status = ?, app_open_date = ?, app_deadline = ?, drive_date = ?, vacancies = ?
            WHERE id = ?
            """,
            (status, app_open_date, app_deadline, drive_date, clean_vac, int(drive_id)),
        )


def update_eligibility_criteria(
    drive_id: int,
    eligible_departments: list[str],
    min_cgpa: float | None,
    max_active_backlogs: int | None,
    required_languages: str,
    required_skills: str,
    preferred_tools: str,
    relevant_subjects: str,
    official_cutoff_note: str,
    historical_cutoff_cgpa: float | None,
    historical_cutoff_source: str,
    historical_cutoff_note: str,
    db_path: Path | None = None,
) -> None:
    if not eligible_departments:
        raise ValueError("Select at least one eligible department.")
    clean_cgpa = validate_cgpa(min_cgpa, "Minimum CGPA", required=False)
    clean_bl = validate_non_negative_int(max_active_backlogs, "Max Active Backlogs")
    clean_hist = validate_cgpa(historical_cutoff_cgpa, "Historical Cutoff CGPA", required=False)
    with db_session(db_path) as conn:
        conn.execute(
            """
            UPDATE eligibility_criteria
            SET eligible_departments = ?, min_cgpa = ?, max_active_backlogs = ?,
                required_languages = ?, required_skills = ?, preferred_tools = ?,
                relevant_subjects = ?, official_cutoff_note = ?,
                historical_cutoff_cgpa = ?, historical_cutoff_source = ?, historical_cutoff_note = ?
            WHERE drive_id = ?
            """,
            (
                ",".join(eligible_departments), clean_cgpa, clean_bl,
                required_languages.strip(), required_skills.strip(), preferred_tools.strip(),
                relevant_subjects.strip(), official_cutoff_note.strip(),
                clean_hist, historical_cutoff_source, historical_cutoff_note.strip(), int(drive_id),
            ),
        )


def delete_drive(drive_id: int, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM placement_drives WHERE id = ?", (int(drive_id),))


# ---------------------------------------------------------------------------
# Offers & Applications
# ---------------------------------------------------------------------------
def list_offers_admin(db_path: Path | None = None) -> pd.DataFrame:
    return _query_df(
        """
        SELECT
            o.id, o.student_id, s.usn, s.full_name, d.code AS dept_code,
            c.name AS company_name, o.company_id, o.drive_id,
            ay.year_label, o.job_role, o.package_lpa, o.offer_date,
            o.offer_status, o.is_primary
        FROM offers o
        JOIN students s ON s.id = o.student_id
        JOIN departments d ON d.id = s.department_id
        JOIN companies c ON c.id = o.company_id
        JOIN academic_years ay ON ay.id = o.academic_year_id
        ORDER BY o.offer_date DESC, o.id DESC
        """,
        db_path=db_path,
    )


def record_offer(
    student_id: int,
    company_id: int,
    academic_year_id: int,
    job_role: str,
    package_lpa: float,
    offer_date: str,
    offer_status: str = "Accepted",
    drive_id: int | None = None,
    is_primary: bool = True,
    db_path: Path | None = None,
) -> int:
    clean_role = validate_non_empty(job_role, "Job Role")
    clean_pkg = validate_package(package_lpa, "Salary Package (LPA)", positive_required=True)
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO offers (
                student_id, company_id, drive_id, academic_year_id,
                job_role, package_lpa, offer_date, offer_status, is_primary, is_demo
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                int(student_id), int(company_id), drive_id, int(academic_year_id),
                clean_role, clean_pkg, str(offer_date), offer_status, 1 if is_primary else 0,
            ),
        )
        # Keep student's placement_status consistent
        conn.execute(
            "UPDATE students SET placement_status = 'Placed' WHERE id = ?",
            (int(student_id),),
        )
        return cur.lastrowid


def delete_offer(offer_id: int, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        row = conn.execute("SELECT student_id FROM offers WHERE id = ?", (int(offer_id),)).fetchone()
        if not row:
            return
        sid = row["student_id"]
        conn.execute("DELETE FROM offers WHERE id = ?", (int(offer_id),))
        rem = conn.execute("SELECT COUNT(*) FROM offers WHERE student_id = ?", (sid,)).fetchone()[0]
        if rem == 0:
            conn.execute("UPDATE students SET placement_status = 'Unplaced' WHERE id = ?", (sid,))


def list_applications_admin(drive_id: int | None = None, db_path: Path | None = None) -> pd.DataFrame:
    where = "WHERE a.drive_id = ?" if drive_id is not None else ""
    params = (int(drive_id),) if drive_id is not None else ()
    return _query_df(
        f"""
        SELECT
            a.id, a.student_id, s.usn, s.full_name, d.code AS dept_code,
            a.drive_id, c.name AS company_name, pd.job_role, ay.year_label,
            a.applied_date, a.status, a.round_reached, a.notes
        FROM applications a
        JOIN students s ON s.id = a.student_id
        JOIN departments d ON d.id = s.department_id
        JOIN placement_drives pd ON pd.id = a.drive_id
        JOIN companies c ON c.id = pd.company_id
        JOIN academic_years ay ON ay.id = pd.academic_year_id
        {where}
        ORDER BY a.applied_date DESC, a.id DESC
        """,
        params,
        db_path=db_path,
    )


def update_application_status(
    application_id: int,
    status: str,
    round_reached: str,
    notes: str = "",
    db_path: Path | None = None,
) -> None:
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE applications SET status = ?, round_reached = ?, notes = ? WHERE id = ?",
            (status, round_reached.strip(), notes.strip(), int(application_id)),
        )


def add_announcement(title: str, category: str, content: str, published_date: str, db_path: Path | None = None) -> int:
    clean_title = validate_non_empty(title, "Title")
    clean_content = validate_non_empty(content, "Content")
    with db_session(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO announcements (title, category, content, published_date, is_active) VALUES (?, ?, ?, ?, 1)",
            (clean_title, category, clean_content, str(published_date)),
        )
        return cur.lastrowid


def delete_announcement(announcement_id: int, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM announcements WHERE id = ?", (int(announcement_id),))
