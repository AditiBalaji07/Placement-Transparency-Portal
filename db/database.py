"""SQLite connection management and relational schema initialization."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from config import DATA_DIR, DB_PATH


class DatabaseError(Exception):
    """Domain-level database error raised with a user-safe message."""


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS academic_years (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year_label TEXT NOT NULL UNIQUE,
    start_year INTEGER NOT NULL,
    end_year INTEGER NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 0 CHECK (is_current IN (0, 1))
);

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usn TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department_id INTEGER NOT NULL,
    academic_year_id INTEGER NOT NULL,
    cgpa REAL NOT NULL CHECK (cgpa >= 0.0 AND cgpa <= 10.0),
    tenth_pct REAL CHECK (tenth_pct IS NULL OR (tenth_pct >= 0.0 AND tenth_pct <= 100.0)),
    twelfth_pct REAL CHECK (twelfth_pct IS NULL OR (twelfth_pct >= 0.0 AND twelfth_pct <= 100.0)),
    active_backlogs INTEGER NOT NULL DEFAULT 0 CHECK (active_backlogs >= 0),
    is_eligible INTEGER NOT NULL DEFAULT 1 CHECK (is_eligible IN (0, 1)),
    placement_status TEXT NOT NULL DEFAULT 'Unplaced'
        CHECK (placement_status IN ('Placed', 'Unplaced', 'Higher Studies', 'Opted Out')),
    is_demo INTEGER NOT NULL DEFAULT 1 CHECK (is_demo IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE RESTRICT,
    FOREIGN KEY (academic_year_id) REFERENCES academic_years(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL CHECK (
        category IN ('Programming Language', 'Technical Skill', 'Tool & Technology', 'Soft Skill')
    ),
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS student_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    proficiency_level TEXT NOT NULL DEFAULT 'Intermediate'
        CHECK (proficiency_level IN ('Beginner', 'Intermediate', 'Advanced')),
    UNIQUE (student_id, skill_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    industry TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    headquarters TEXT NOT NULL DEFAULT '',
    website TEXT NOT NULL DEFAULT '',
    tier TEXT NOT NULL DEFAULT 'Standard'
        CHECK (tier IN ('Marquee', 'Super Dream', 'Dream', 'Standard')),
    is_demo INTEGER NOT NULL DEFAULT 1 CHECK (is_demo IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS placement_drives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    academic_year_id INTEGER NOT NULL,
    job_role TEXT NOT NULL,
    job_location TEXT NOT NULL DEFAULT 'Bengaluru',
    package_min_lpa REAL CHECK (package_min_lpa IS NULL OR package_min_lpa >= 0),
    package_max_lpa REAL CHECK (package_max_lpa IS NULL OR package_max_lpa >= 0),
    package_disclosed INTEGER NOT NULL DEFAULT 1 CHECK (package_disclosed IN (0, 1)),
    vacancies INTEGER CHECK (vacancies IS NULL OR vacancies >= 0),
    app_open_date TEXT,
    app_deadline TEXT,
    drive_date TEXT,
    status TEXT NOT NULL DEFAULT 'Upcoming'
        CHECK (status IN ('Upcoming', 'Active', 'Completed')),
    selection_rounds TEXT NOT NULL DEFAULT 'Aptitude Test|Technical Interview|HR Interview',
    drive_notes TEXT NOT NULL DEFAULT '',
    is_demo INTEGER NOT NULL DEFAULT 1 CHECK (is_demo IN (0, 1)),
    UNIQUE (company_id, academic_year_id, job_role),
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY (academic_year_id) REFERENCES academic_years(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS eligibility_criteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    drive_id INTEGER NOT NULL UNIQUE,
    eligible_departments TEXT NOT NULL,
    min_cgpa REAL CHECK (min_cgpa IS NULL OR (min_cgpa >= 0.0 AND min_cgpa <= 10.0)),
    min_tenth_pct REAL CHECK (min_tenth_pct IS NULL OR (min_tenth_pct >= 0.0 AND min_tenth_pct <= 100.0)),
    min_twelfth_pct REAL CHECK (min_twelfth_pct IS NULL OR (min_twelfth_pct >= 0.0 AND min_twelfth_pct <= 100.0)),
    max_active_backlogs INTEGER CHECK (max_active_backlogs IS NULL OR max_active_backlogs >= 0),
    backlog_history_allowed INTEGER NOT NULL DEFAULT 1 CHECK (backlog_history_allowed IN (0, 1)),
    graduation_years TEXT NOT NULL DEFAULT '2026',
    required_languages TEXT NOT NULL DEFAULT '',
    required_skills TEXT NOT NULL DEFAULT '',
    preferred_tools TEXT NOT NULL DEFAULT '',
    relevant_subjects TEXT NOT NULL DEFAULT '',
    official_cutoff_note TEXT NOT NULL DEFAULT '',
    historical_cutoff_cgpa REAL CHECK (historical_cutoff_cgpa IS NULL OR (historical_cutoff_cgpa >= 0.0 AND historical_cutoff_cgpa <= 10.0)),
    historical_cutoff_source TEXT NOT NULL DEFAULT 'Not Disclosed'
        CHECK (historical_cutoff_source IN ('Official Requirement', 'Historical Shortlist', 'Estimated / Unverified', 'Not Disclosed')),
    historical_cutoff_note TEXT NOT NULL DEFAULT '',
    prev_shortlisted_count INTEGER CHECK (prev_shortlisted_count IS NULL OR prev_shortlisted_count >= 0),
    prev_selected_count INTEGER CHECK (prev_selected_count IS NULL OR prev_selected_count >= 0),
    FOREIGN KEY (drive_id) REFERENCES placement_drives(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    drive_id INTEGER NOT NULL,
    applied_date TEXT NOT NULL DEFAULT (date('now')),
    status TEXT NOT NULL DEFAULT 'Applied'
        CHECK (status IN ('Applied', 'Shortlisted', 'Interviewed', 'Selected', 'Rejected', 'Withdrawn')),
    round_reached TEXT NOT NULL DEFAULT 'Application Screening',
    notes TEXT NOT NULL DEFAULT '',
    UNIQUE (student_id, drive_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (drive_id) REFERENCES placement_drives(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS offers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    company_id INTEGER NOT NULL,
    drive_id INTEGER,
    academic_year_id INTEGER NOT NULL,
    job_role TEXT NOT NULL,
    package_lpa REAL NOT NULL CHECK (package_lpa > 0),
    offer_date TEXT NOT NULL,
    offer_status TEXT NOT NULL DEFAULT 'Accepted'
        CHECK (offer_status IN ('Offered', 'Accepted', 'Declined')),
    is_primary INTEGER NOT NULL DEFAULT 1 CHECK (is_primary IN (0, 1)),
    is_demo INTEGER NOT NULL DEFAULT 1 CHECK (is_demo IN (0, 1)),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
    FOREIGN KEY (drive_id) REFERENCES placement_drives(id) ON DELETE SET NULL,
    FOREIGN KEY (academic_year_id) REFERENCES academic_years(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Placement Update'
        CHECK (category IN ('Placement Update', 'Upcoming Drive', 'Result', 'Policy', 'Workshop')),
    content TEXT NOT NULL,
    published_date TEXT NOT NULL DEFAULT (date('now')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS admin_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Placement Administrator',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS career_guidance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_code TEXT NOT NULL,
    target_role TEXT NOT NULL,
    industry TEXT NOT NULL,
    programming_languages TEXT NOT NULL,
    technical_skills TEXT NOT NULL,
    core_subjects TEXT NOT NULL,
    interview_topics TEXT NOT NULL,
    learning_areas TEXT NOT NULL,
    UNIQUE (department_code, target_role, industry)
);

CREATE INDEX IF NOT EXISTS idx_students_dept_year ON students(department_id, academic_year_id);
CREATE INDEX IF NOT EXISTS idx_student_skills_student ON student_skills(student_id);
CREATE INDEX IF NOT EXISTS idx_student_skills_skill ON student_skills(skill_id);
CREATE INDEX IF NOT EXISTS idx_drives_company_year ON placement_drives(company_id, academic_year_id);
CREATE INDEX IF NOT EXISTS idx_drives_status ON placement_drives(status);
CREATE INDEX IF NOT EXISTS idx_offers_student ON offers(student_id);
CREATE INDEX IF NOT EXISTS idx_offers_company_year ON offers(company_id, academic_year_id);
CREATE INDEX IF NOT EXISTS idx_applications_drive ON applications(drive_id);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with foreign keys enabled."""
    target = Path(db_path) if db_path is not None else DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Transactional context manager that commits on success and rolls back on error."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise DatabaseError(f"Duplicate or invalid record constraint violated: {exc}") from exc
    except sqlite3.Error as exc:
        conn.rollback()
        raise DatabaseError(f"Database operation failed: {exc}") from exc
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Initialize all relational tables and indexes if they do not exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
