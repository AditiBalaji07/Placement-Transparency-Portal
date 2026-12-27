"""Automated unit and integration tests for CampusPlacements."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from config import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, DEPARTMENTS
from db.database import init_db
from db.repositories import (
    add_company,
    add_skill,
    add_student,
    delete_company,
    delete_offer,
    delete_student,
    get_student_skills,
    list_academic_years,
    list_companies,
    list_departments,
    list_drives_full,
    list_students_admin,
    record_offer,
    set_student_skills,
    update_student,
)
from db.seed_data import seed_database
from services.analytics import (
    get_company_detail_insights,
    get_department_skill_heatmap,
    get_department_summary,
    get_overview_metrics,
    get_role_skill_matrix,
    get_salary_analytics_df,
    get_skill_analytics,
    get_top_companies,
    get_yearly_trends,
)
from services.auth import authenticate_admin, change_admin_password, hash_password, verify_password
from services.reports import generate_report_bundle
from services.validation import validate_cgpa, validate_date_order, validate_email, validate_usn


class TestCampusPlacements(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_cp.db"
        init_db(self.db_path)
        self.assertTrue(seed_database(self.db_path, force=True))

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_seed_volumes_and_idempotency(self) -> None:
        self.assertFalse(seed_database(self.db_path, force=False))
        depts = list_departments(self.db_path)
        self.assertEqual(len(depts), 8)
        self.assertEqual(set(depts["code"]), {d[0] for d in DEPARTMENTS})

        students = list_students_admin(db_path=self.db_path)
        self.assertGreaterEqual(len(students), 80)

        companies = list_companies(self.db_path)
        self.assertGreaterEqual(len(companies), 12)

        years = list_academic_years(self.db_path)
        self.assertGreaterEqual(len(years), 3)

        drives = list_drives_full(self.db_path)
        self.assertIn("Active", set(drives["status"]))
        self.assertIn("Upcoming", set(drives["status"]))
        self.assertIn("Completed", set(drives["status"]))
        # Verify undisclosed package records exist
        self.assertTrue((drives["package_disclosed"] == 0).any())
        # Verify cutoff source transparency labels exist
        self.assertIn("Historical Shortlist", set(drives["historical_cutoff_source"]))
        self.assertIn("Not Disclosed", set(drives["historical_cutoff_source"]))

    def test_authentication_and_password_change(self) -> None:
        h = hash_password("Secret#123")
        self.assertTrue(verify_password("Secret#123", h))
        self.assertFalse(verify_password("Wrong#123", h))

        user = authenticate_admin(DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD, db_path=self.db_path)
        self.assertIsNotNone(user)
        self.assertIsNone(authenticate_admin(DEFAULT_ADMIN_USERNAME, "badpassword", db_path=self.db_path))

        ok, _ = change_admin_password(user["id"], "badold", "NewPass@2027", db_path=self.db_path)
        self.assertFalse(ok)
        ok, _ = change_admin_password(user["id"], DEFAULT_ADMIN_PASSWORD, "short", db_path=self.db_path)
        self.assertFalse(ok)
        ok, _ = change_admin_password(user["id"], DEFAULT_ADMIN_PASSWORD, "NewPass@2027", db_path=self.db_path)
        self.assertTrue(ok)
        self.assertIsNotNone(authenticate_admin(DEFAULT_ADMIN_USERNAME, "NewPass@2027", db_path=self.db_path))

    def test_validation_helpers(self) -> None:
        self.assertEqual(validate_usn("1dt23cs099"), "1DT23CS099")
        with self.assertRaises(ValueError):
            validate_usn("ab")
        self.assertEqual(validate_email("User@Demo.EDU"), "user@demo.edu")
        with self.assertRaises(ValueError):
            validate_email("not-an-email")
        self.assertEqual(validate_cgpa(8.456), 8.46)
        with self.assertRaises(ValueError):
            validate_cgpa(10.5)
        with self.assertRaises(ValueError):
            validate_date_order("2026-12-20", "2026-12-10", "Open", "Close")

    def test_student_skill_offer_crud_and_duplicate_prevention(self) -> None:
        depts = list_departments(self.db_path)
        cs_id = int(depts[depts["code"] == "CS"].iloc[0]["id"])
        yr_id = int(list_academic_years(self.db_path).iloc[0]["id"])

        sid = add_student(
            "1DT23CS999", "Test Student", "test999@demo.edu",
            cs_id, yr_id, 8.75, 92.0, 90.0, 0, True, "Unplaced",
            db_path=self.db_path,
        )
        # Duplicate USN or email must raise ValueError
        with self.assertRaises(ValueError):
            add_student(
                "1DT23CS999", "Dup Student", "other@demo.edu",
                cs_id, yr_id, 7.5, 80.0, 80.0, 0, True, "Unplaced",
                db_path=self.db_path,
            )

        sk_id = add_skill("Kubernetes", "Tool & Technology", "Container orchestration", db_path=self.db_path)
        set_student_skills(sid, [(sk_id, "Intermediate")], db_path=self.db_path)
        self.assertEqual(len(get_student_skills(sid, db_path=self.db_path)), 1)

        update_student(
            sid, "Test Student Updated", "test999@demo.edu",
            cs_id, yr_id, 8.9, 92.0, 90.0, 0, True, "Unplaced",
            db_path=self.db_path,
        )

        cid = add_company("UnitTest Corp", "Software", "Demo desc", "Bengaluru", "", "Dream", db_path=self.db_path)
        oid = record_offer(sid, cid, yr_id, "Backend Intern", 12.5, "2026-12-20", "Accepted", db_path=self.db_path)

        st_row = list_students_admin(search="1DT23CS999", db_path=self.db_path).iloc[0]
        self.assertEqual(st_row["placement_status"], "Placed")

        delete_offer(oid, db_path=self.db_path)
        st_row2 = list_students_admin(search="1DT23CS999", db_path=self.db_path).iloc[0]
        self.assertEqual(st_row2["placement_status"], "Unplaced")

        delete_company(cid, db_path=self.db_path)
        delete_student(sid, db_path=self.db_path)
        self.assertTrue(list_students_admin(search="1DT23CS999", db_path=self.db_path).empty)

    def test_analytics_accuracy_and_privacy(self) -> None:
        m = get_overview_metrics("All Years", db_path=self.db_path)
        self.assertGreater(m["total_students"], 0)
        self.assertGreater(m["total_offers"], m["total_placed"])  # includes dual offers
        self.assertGreaterEqual(m["highest_package"], m["avg_package"])
        self.assertAlmostEqual(
            m["placement_pct"],
            round(m["total_placed"] / m["total_students"] * 100.0, 1),
            places=1,
        )

        dept_df = get_department_summary("All Years", db_path=self.db_path)
        self.assertEqual(len(dept_df), 8)
        self.assertEqual(int(dept_df["total_students"].sum()), m["total_students"])

        # Verify no PII in public analytics tables
        pii_cols = {"full_name", "email", "usn"}
        self.assertFalse(pii_cols & set(get_salary_analytics_df(db_path=self.db_path).columns))
        self.assertFalse(pii_cols & set(get_top_companies(db_path=self.db_path).columns))
        self.assertFalse(pii_cols & set(get_yearly_trends(db_path=self.db_path).columns))

        # Skill analytics non-empty for every department
        for code, _ in DEPARTMENTS:
            sk_df, denom = get_skill_analytics(department_code=code, db_path=self.db_path)
            self.assertGreater(denom, 0, f"Expected placed students for {code}")
            self.assertFalse(sk_df.empty, f"Expected skills for {code}")
            self.assertTrue((sk_df["pct_placed"] <= 100.0).all())

        self.assertFalse(get_department_skill_heatmap(db_path=self.db_path).empty)
        self.assertFalse(get_role_skill_matrix(db_path=self.db_path).empty)

        comp_name = list_companies(self.db_path).iloc[0]["name"]
        insights = get_company_detail_insights(comp_name, db_path=self.db_path)
        self.assertIn("profile", insights)
        self.assertIn("skills", insights)

    def test_all_reports_csv_and_pdf(self) -> None:
        report_types = [
            "Overall College Placement Report",
            "Department-Wise Placement Report",
            "Company-Wise Recruitment Report",
            "Skills Distribution Report",
            "Salary Analytics Report",
            "Upcoming Recruitment Schedule",
        ]
        for rtype in report_types:
            base, df, csv_bytes, pdf_bytes = generate_report_bundle(
                rtype, year_label="All Years", department_code="CS", db_path=self.db_path
            )
            self.assertTrue(base)
            self.assertIsNotNone(df)
            self.assertGreater(len(csv_bytes), 20, f"Empty CSV for {rtype}")
            self.assertTrue(pdf_bytes.startswith(b"%PDF-"), f"Invalid PDF header for {rtype}")
            self.assertGreater(len(pdf_bytes), 1000, f"Unexpectedly tiny PDF for {rtype}")


if __name__ == "__main__":
    unittest.main()
