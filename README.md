# CampusPlacements — College Placement Transparency & Career Insights Portal

A modular Python & Streamlit web application designed as a **student-and-parent-facing placement transparency and career information portal**, paired with an authenticated **Administrator Dashboard**.

> **DEMONSTRATION DATA NOTICE:** All student profiles, companies, salary packages, eligibility rules, historical cutoffs, and schedules pre-loaded into SQLite are synthetic **DEMONSTRATION DATA** created for academic presentation. They do not represent actual institutional placement statistics.

---

## Key Features

1. **Home Overview Dashboard** — Dynamically calculated KPIs (graduating students, placed students, placement %, recruiting companies, total offers, avg/median/highest packages), multi-year trends, placement distribution, department comparison, top recruiters, upcoming drives, and announcements.
2. **Department-Wise Analytics** — Detailed breakdown and year-wise comparisons across all **8 departments**:
   - Computer Science & Engineering (`CS`)
   - Artificial Intelligence & Data Science (`AI & DS`)
   - Artificial Intelligence & Machine Learning (`AI & ML`)
   - Electronics & Communication Engineering (`ECE`)
   - Electrical & Electronics Engineering (`EEE`)
   - Industrial Engineering & Management (`IEM`)
   - Mechanical Engineering (`MECH`)
   - Civil Engineering (`CIVIL`)
3. **Skills & Placement Insights** — Tracks non-uniform student skill profiles across Programming Languages, Technical Skills, Tools & Technologies, and Soft Skills. Filter by department, academic year, job role, and company, plus an 8-department skill prevalence heatmap.
4. **Upcoming Company Recruitment** — Searchable & filterable drives (`Active`, `Upcoming`, `Completed`), card/table views, undisclosed-package handling, and an interactive timeline/calendar schedule.
5. **Company Eligibility & Interview Cutoffs** — Clear separation between **Official Minimum Eligibility Criteria**, **Historical Shortlist Cutoffs**, **Estimated / Unverified**, and **Not Disclosed** information, plus technical requirements and ordered selection rounds.
6. **Company-Wise Placement Insights** — Recruiter profile, departments hired, roles, compensation summary, selected-student skills, historical trends, and cross-company scatter comparison.
7. **Career Preparation Guidance** — Structured preparation roadmaps by department, target job role, and preferred industry (explicitly framed as educational guidance, not placement prediction).
8. **Reports & Downloads** — One-click export in **CSV** and institutional navy-themed **ReportLab PDF** for all 6 report types: Overall College Placement, Department-Wise, Company-Wise Recruitment, Skills Distribution, Salary Analytics, and Upcoming Recruitment Schedule.
9. **Administrator Dashboard** — Salted PBKDF2-HMAC-SHA256 authentication protecting all individual student records and CRUD operations: students, skill profiles, skill catalog, companies, placement drives, eligibility criteria, offers, application statuses, announcements, quick reports, and password change.

---

## Privacy & Transparency Safeguards

- **No PII on Public Pages:** Public analytics never return or render student names, emails, USNs, or confidential records.
- **Explicit Cutoff Provenance:** Historical or estimated shortlisting cutoffs are never presented as official company requirements.
- **Persistent Relational SQLite Storage:** Enforced foreign keys, uniqueness constraints, and CHECK constraints across `academic_years`, `departments`, `students`, `skills`, `student_skills`, `companies`, `placement_drives`, `eligibility_criteria`, `applications`, `offers`, `announcements`, `admin_users`, and `career_guidance`.

---

## Project Structure

```text
CampusPlacements/
├── app.py                        # Main Streamlit entrypoint & sidebar navigation
├── config.py                     # Palette, departments, paths, constants
├── requirements.txt
├── README.md
├── .streamlit/config.toml        # Institutional navy/light theme config
├── data/campus_placements.db     # Auto-initialized SQLite database
├── db/
│   ├── database.py               # Connection manager & relational schema
│   ├── seed_data.py              # Deterministic synthetic DEMONSTRATION DATA seeder
│   └── repositories.py           # Validated CRUD repository functions
├── services/
│   ├── auth.py                   # PBKDF2-HMAC-SHA256 auth helpers
│   ├── validation.py             # Input & business-rule validators
│   ├── analytics.py              # Dynamic Pandas aggregations (anonymized)
│   └── reports.py                # CSV & ReportLab PDF generators
├── ui/
│   ├── styles.py                 # Institutional CSS & Plotly theme helper
│   └── components.py             # Reusable KPI cards, badges, banners, footer
├── views/                        # Modular portal pages
└── tests/
    └── test_campus_placements.py # Automated unit & integration test suite
```

---

## Local Setup & Execution

1. **Navigate to the project directory:**
   ```bash
   cd CampusPlacements
   ```

2. **(Optional) Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Initialize / re-seed the demonstration database (optional — `app.py` auto-seeds on first launch):**
   ```bash
   python -m db.seed_data
   ```

5. **Run the web application:**
   ```bash
   python -m streamlit run app.py
   ```
   Open the local URL printed in the terminal (default: `http://localhost:8501`).

---

## Demo Administrator Credentials

- **Username:** `admin`
- **Password:** `CampusAdmin@2026`

> You can update the administrator password inside **Admin Dashboard → Announcements & Settings → Administrator Password Settings**.

---

## Running Automated Tests

```bash
python -m unittest discover -s tests -v
```
