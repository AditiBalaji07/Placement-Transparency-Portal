"""Authenticated Administrator Dashboard for managing all placement records."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from config import (
    APPLICATION_STATUSES,
    CUTOFF_SOURCE_TYPES,
    DEFAULT_ADMIN_USERNAME,
    DRIVE_STATUSES,
    OFFER_STATUSES,
    SKILL_CATEGORIES,
)
from db.repositories import (
    add_announcement,
    add_company,
    add_skill,
    add_student,
    create_drive_with_eligibility,
    delete_announcement,
    delete_company,
    delete_drive,
    delete_offer,
    delete_student,
    get_student_skills,
    list_academic_years,
    list_announcements,
    list_applications_admin,
    list_companies,
    list_departments,
    list_drives_full,
    list_offers_admin,
    list_skills,
    list_students_admin,
    record_offer,
    set_student_skills,
    update_application_status,
    update_company,
    update_drive_schedule_and_status,
    update_eligibility_criteria,
    update_student,
)
from services.auth import authenticate_admin, change_admin_password
from services.reports import generate_report_bundle
from ui.components import render_kpi_card, render_page_header, render_section_title


def _render_login() -> None:
    render_page_header(
        "Administrator Dashboard — Sign In",
        "Restricted portal for placement officers to manage students, skill profiles, companies, drives, eligibility cutoffs, offers, and applications.",
    )

    _, center, _ = st.columns([1.1, 1.4, 1.1])
    with center:
        st.markdown(
            """
            <div class="cp-card" style="margin-top:0.8rem;">
                <h3>Placement Officer Authentication</h3>
                <p>Individual student records and CRUD operations are strictly protected behind PBKDF2-HMAC-SHA256 salted password authentication.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("admin_login_form", clear_on_submit=False):
            username = st.text_input("Username", value="", placeholder="admin")
            password = st.text_input("Password", type="password", placeholder="Enter administrator password")
            submitted = st.form_submit_button("Sign In", type="primary", width="stretch")
            if submitted:
                user = authenticate_admin(username, password)
                if user:
                    st.session_state["admin_user"] = user
                    st.success(f"Welcome, {user['full_name']}!")
                    st.rerun()
                else:
                    st.error("Invalid username or password. Please verify your credentials.")

        st.info(
            f"**Demo Evaluation Credentials:** Username `{DEFAULT_ADMIN_USERNAME}` — "
            f"Password see `README.md` (`config.py`: `DEFAULT_ADMIN_PASSWORD`). Change password inside Admin → Settings after login."
        )


def _tab_students() -> None:
    depts_df = list_departments()
    years_df = list_academic_years()
    dept_map = {r["code"]: int(r["id"]) for _, r in depts_df.iterrows()}
    year_map = {r["year_label"]: int(r["id"]) for _, r in years_df.iterrows()}

    render_section_title("Student Records Directory (Admin Only)")
    fc1, fc2, fc3 = st.columns([1.0, 1.0, 1.8])
    with fc1:
        f_dept = st.selectbox("Filter Dept", ["All"] + list(dept_map.keys()), key="adm_st_dept")
    with fc2:
        f_yr = st.selectbox("Filter Year", ["All"] + list(year_map.keys()), key="adm_st_yr")
    with fc3:
        f_q = st.text_input("Search USN / Name / Email", key="adm_st_search")

    st_df = list_students_admin(f_dept, f_yr, f_q)
    st.dataframe(
        st_df[["id", "usn", "full_name", "email", "dept_code", "year_label", "cgpa", "active_backlogs", "placement_status", "skills_list"]].rename(
            columns={
                "id": "ID", "usn": "USN", "full_name": "Name", "email": "Email",
                "dept_code": "Dept", "year_label": "Year", "cgpa": "CGPA",
                "active_backlogs": "Backlogs", "placement_status": "Status", "skills_list": "Skills",
            }
        ),
        width="stretch",
        hide_index=True,
    )

    c_add, c_edit = st.columns(2)
    with c_add:
        with st.expander("➕ Add New Student Record", expanded=False):
            with st.form("add_student_form"):
                usn = st.text_input("USN*", placeholder="e.g. 1DT23CS099")
                full_name = st.text_input("Full Name*")
                email = st.text_input("Email*", placeholder="student@demo.edu")
                sc1, sc2 = st.columns(2)
                dept_code = sc1.selectbox("Department", list(dept_map.keys()), key="add_st_dept")
                year_lbl = sc2.selectbox("Academic Year", list(year_map.keys()), key="add_st_yr")
                sc3, sc4, sc5 = st.columns(3)
                cgpa = sc3.number_input("CGPA", 0.0, 10.0, 7.5, 0.05)
                tenth = sc4.number_input("10th %", 0.0, 100.0, 82.0, 0.5)
                twelfth = sc5.number_input("12th %", 0.0, 100.0, 80.0, 0.5)
                sc6, sc7 = st.columns(2)
                backlogs = sc6.number_input("Active Backlogs", 0, 20, 0, 1)
                status = sc7.selectbox("Placement Status", ["Unplaced", "Placed", "Higher Studies", "Opted Out"])
                is_elig = st.checkbox("Eligible for Placement Drives", value=True)
                if st.form_submit_button("Save Student", type="primary"):
                    try:
                        add_student(
                            usn, full_name, email, dept_map[dept_code], year_map[year_lbl],
                            cgpa, tenth, twelfth, int(backlogs), is_elig, status,
                        )
                        st.success("Student added successfully.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    with c_edit:
        with st.expander("✏️ Edit / Delete Existing Student", expanded=False):
            all_st = list_students_admin()
            if all_st.empty:
                st.info("No students available.")
            else:
                labels = {int(r["id"]): f"{r['usn']} — {r['full_name']} ({r['dept_code']})" for _, r in all_st.iterrows()}
                sel_sid = st.selectbox("Select Student", list(labels.keys()), format_func=lambda k: labels[k], key="edit_st_sel")
                cur = all_st[all_st["id"] == sel_sid].iloc[0]
                with st.form("edit_student_form"):
                    e_name = st.text_input("Full Name", value=str(cur["full_name"]))
                    e_email = st.text_input("Email", value=str(cur["email"]))
                    ec1, ec2 = st.columns(2)
                    e_dept = ec1.selectbox("Department", list(dept_map.keys()), index=list(dept_map.keys()).index(cur["dept_code"]))
                    e_yr = ec2.selectbox("Academic Year", list(year_map.keys()), index=list(year_map.keys()).index(cur["year_label"]))
                    ec3, ec4, ec5 = st.columns(3)
                    e_cgpa = ec3.number_input("CGPA", 0.0, 10.0, float(cur["cgpa"]), 0.05)
                    e_10 = ec4.number_input("10th %", 0.0, 100.0, float(cur["tenth_pct"] or 0.0), 0.5)
                    e_12 = ec5.number_input("12th %", 0.0, 100.0, float(cur["twelfth_pct"] or 0.0), 0.5)
                    ec6, ec7 = st.columns(2)
                    e_bl = ec6.number_input("Active Backlogs", 0, 20, int(cur["active_backlogs"]), 1)
                    st_opts = ["Unplaced", "Placed", "Higher Studies", "Opted Out"]
                    e_status = ec7.selectbox("Status", st_opts, index=st_opts.index(cur["placement_status"]))
                    e_elig = st.checkbox("Eligible", value=bool(cur["is_eligible"]))
                    b1, b2 = st.columns(2)
                    save_btn = b1.form_submit_button("Update Student", type="primary")
                    del_btn = b2.form_submit_button("Delete Student")
                    if save_btn:
                        try:
                            update_student(
                                sel_sid, e_name, e_email, dept_map[e_dept], year_map[e_yr],
                                e_cgpa, e_10, e_12, int(e_bl), e_elig, e_status,
                            )
                            st.success("Student record updated.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                    if del_btn:
                        try:
                            delete_student(sel_sid)
                            st.warning("Student deleted.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))


def _tab_skills() -> None:
    render_section_title("Update Student Skill Profiles")
    all_st = list_students_admin()
    skills_df = list_skills()

    if not all_st.empty and not skills_df.empty:
        labels = {int(r["id"]): f"{r['usn']} — {r['full_name']} ({r['dept_code']} • {r['placement_status']})" for _, r in all_st.iterrows()}
        sel_sid = st.selectbox("Select Student to Manage Skills", list(labels.keys()), format_func=lambda k: labels[k], key="sk_adm_st")
        cur_sk = get_student_skills(sel_sid)
        cur_names = cur_sk["name"].tolist() if not cur_sk.empty else []
        cur_profs = dict(zip(cur_sk["name"], cur_sk["proficiency_level"])) if not cur_sk.empty else {}

        skill_id_map = dict(zip(skills_df["name"], skills_df["id"]))
        with st.form("update_student_skills_form"):
            chosen_names = st.multiselect("Assigned Skills", skills_df["name"].tolist(), default=cur_names)
            default_prof = st.selectbox("Default Proficiency for Newly Added Skills", ["Beginner", "Intermediate", "Advanced"], index=1)
            if st.form_submit_button("Save Skill Profile", type="primary"):
                entries = [(int(skill_id_map[n]), cur_profs.get(n, default_prof)) for n in chosen_names]
                try:
                    set_student_skills(sel_sid, entries)
                    st.success(f"Updated skill profile ({len(entries)} skills).")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    render_section_title("Skills Catalog")
    cs1, cs2 = st.columns([1.4, 1.0])
    with cs1:
        st.dataframe(skills_df[["name", "category", "description"]], width="stretch", hide_index=True)
    with cs2:
        with st.form("add_skill_form"):
            sk_name = st.text_input("New Skill Name*")
            sk_cat = st.selectbox("Category", SKILL_CATEGORIES)
            sk_desc = st.text_input("Short Description")
            if st.form_submit_button("Add Skill to Catalog", type="primary"):
                try:
                    add_skill(sk_name, sk_cat, sk_desc)
                    st.success(f"Added skill '{sk_name}'.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))


def _tab_companies() -> None:
    render_section_title("Manage Recruiting Companies")
    comp_df = list_companies()
    st.dataframe(comp_df[["id", "name", "industry", "headquarters", "tier"]], width="stretch", hide_index=True)

    c1, c2 = st.columns(2)
    with c1:
        with st.expander("➕ Add Company", expanded=False):
            with st.form("add_comp_form"):
                name = st.text_input("Company Name*")
                ind = st.text_input("Industry*", placeholder="e.g. IT & Cloud Software")
                desc = st.text_area("Description")
                hq = st.text_input("Headquarters", value="Bengaluru")
                web = st.text_input("Website", placeholder="https://example.com")
                tier = st.selectbox("Tier", ["Marquee", "Super Dream", "Dream", "Standard"], index=2)
                if st.form_submit_button("Add Company", type="primary"):
                    try:
                        add_company(name, ind, desc, hq, web, tier)
                        st.success(f"Added '{name}'.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    with c2:
        with st.expander("✏️ Edit / Delete Company", expanded=False):
            if not comp_df.empty:
                cmap = {int(r["id"]): str(r["name"]) for _, r in comp_df.iterrows()}
                sel_cid = st.selectbox("Select Company", list(cmap.keys()), format_func=lambda k: cmap[k], key="ed_comp_sel")
                row = comp_df[comp_df["id"] == sel_cid].iloc[0]
                tiers = ["Marquee", "Super Dream", "Dream", "Standard"]
                with st.form("edit_comp_form"):
                    en = st.text_input("Name", value=str(row["name"]))
                    ei = st.text_input("Industry", value=str(row["industry"]))
                    ed = st.text_area("Description", value=str(row["description"]))
                    eh = st.text_input("HQ", value=str(row["headquarters"]))
                    ew = st.text_input("Website", value=str(row["website"]))
                    et = st.selectbox("Tier", tiers, index=tiers.index(row["tier"]))
                    b1, b2 = st.columns(2)
                    up = b1.form_submit_button("Update", type="primary")
                    dl = b2.form_submit_button("Delete")
                    if up:
                        try:
                            update_company(sel_cid, en, ei, ed, eh, ew, et)
                            st.success("Company updated.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                    if dl:
                        try:
                            delete_company(sel_cid)
                            st.warning("Company deleted.")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))


def _tab_drives() -> None:
    render_section_title("Placement Drives, Schedules & Eligibility Criteria")
    drives_df = list_drives_full()
    comp_df = list_companies()
    years_df = list_academic_years()
    depts_df = list_departments()
    dept_codes = depts_df["code"].tolist()

    if not drives_df.empty:
        st.dataframe(
            drives_df[["drive_id", "company_name", "job_role", "year_label", "eligible_departments", "min_cgpa", "app_deadline", "drive_date", "status"]],
            width="stretch",
            hide_index=True,
        )

    with st.expander("➕ Create New Recruitment Drive + Eligibility Criteria", expanded=False):
        cmap = {int(r["id"]): str(r["name"]) for _, r in comp_df.iterrows()}
        ymap = {r["year_label"]: int(r["id"]) for _, r in years_df.iterrows()}
        with st.form("create_drive_form"):
            d1, d2, d3 = st.columns(3)
            cid = d1.selectbox("Company", list(cmap.keys()), format_func=lambda k: cmap[k])
            yr_lbl = d2.selectbox("Academic Year", list(ymap.keys()))
            status = d3.selectbox("Status", DRIVE_STATUSES, index=0)
            r1, r2, r3 = st.columns(3)
            role = r1.text_input("Job Role*", placeholder="Software Engineer")
            loc = r2.text_input("Location", value="Bengaluru")
            vac = r3.number_input("Vacancies", 0, 500, 5, 1)
            p1, p2, p3 = st.columns(3)
            disc = p1.checkbox("Disclose Package?", value=True)
            pmin = p2.number_input("Min Package (LPA)", 0.0, 200.0, 6.0, 0.5)
            pmax = p3.number_input("Max Package (LPA)", 0.0, 200.0, 10.0, 0.5)
            dt1, dt2, dt3 = st.columns(3)
            open_dt = dt1.date_input("App Open Date", value=date.today())
            dl_dt = dt2.date_input("App Deadline", value=date.today())
            drv_dt = dt3.date_input("Recruitment Date", value=date.today())
            elig_depts = st.multiselect("Eligible Departments*", dept_codes, default=["CS", "AI & DS"])
            el1, el2, el3, el4 = st.columns(4)
            min_cgpa = el1.number_input("Official Min CGPA", 0.0, 10.0, 6.5, 0.1)
            min_10 = el2.number_input("Min 10th %", 0.0, 100.0, 60.0, 1.0)
            min_12 = el3.number_input("Min 12th %", 0.0, 100.0, 60.0, 1.0)
            max_bl = el4.number_input("Max Active Backlogs", 0, 10, 0, 1)
            rounds = st.text_input("Selection Rounds (pipe | separated)", value="Aptitude Test|Coding Assessment|Technical Interview|HR Interview")
            req_l = st.text_input("Required Languages", value="Python, SQL")
            req_s = st.text_input("Required Technical Skills", value="DSA, OOP, DBMS")
            pref_t = st.text_input("Preferred Tools", value="Git")
            subj = st.text_input("Relevant Subjects", value="Algorithms, DBMS, OS")
            off_note = st.text_input("Official Cutoff Note", value="Minimum eligibility stated in drive notification.")
            hc1, hc2 = st.columns(2)
            hist_src = hc1.selectbox("Historical Cutoff Source", CUTOFF_SOURCE_TYPES, index=3)
            hist_cgpa = hc2.number_input("Historical Shortlist CGPA (0 = blank)", 0.0, 10.0, 0.0, 0.1)
            hist_note = st.text_input("Historical Cutoff Note", value="Not disclosed by recruiter.")
            if st.form_submit_button("Create Drive", type="primary"):
                try:
                    create_drive_with_eligibility(
                        cid, ymap[yr_lbl], role, loc, disc, pmin, pmax, int(vac),
                        open_dt.isoformat(), dl_dt.isoformat(), drv_dt.isoformat(), status,
                        rounds, "", elig_depts, min_cgpa, min_10, min_12, int(max_bl),
                        yr_lbl.split("-")[1], req_l, req_s, pref_t, subj,
                        off_note, None if hist_cgpa == 0.0 else hist_cgpa, hist_src, hist_note,
                    )
                    st.success("Drive & eligibility criteria created.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    if not drives_df.empty:
        dlabels = {int(r["drive_id"]): f"#{int(r['drive_id'])} {r['company_name']} — {r['job_role']} ({r['year_label']})" for _, r in drives_df.iterrows()}
        sel_did = st.selectbox("Select Drive to Update Schedule / Eligibility", list(dlabels.keys()), format_func=lambda k: dlabels[k], key="adm_drv_sel")
        cur = drives_df[drives_df["drive_id"] == sel_did].iloc[0]

        u1, u2 = st.columns(2)
        with u1:
            with st.form("upd_sched_form"):
                st.markdown("**Update Schedule & Status**")
                us = st.selectbox("Status", DRIVE_STATUSES, index=DRIVE_STATUSES.index(cur["status"]))
                uv = st.number_input("Vacancies", 0, 500, int(cur["vacancies"] or 0), 1)
                uo = st.date_input("Open Date", value=date.fromisoformat(str(cur["app_open_date"])) if cur["app_open_date"] else date.today())
                udl = st.date_input("Deadline", value=date.fromisoformat(str(cur["app_deadline"])) if cur["app_deadline"] else date.today())
                udr = st.date_input("Drive Date", value=date.fromisoformat(str(cur["drive_date"])) if cur["drive_date"] else date.today())
                b1, b2 = st.columns(2)
                ok = b1.form_submit_button("Save Schedule", type="primary")
                rm = b2.form_submit_button("Delete Drive")
                if ok:
                    try:
                        update_drive_schedule_and_status(sel_did, us, uo.isoformat(), udl.isoformat(), udr.isoformat(), int(uv))
                        st.success("Drive schedule updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
                if rm:
                    delete_drive(sel_did)
                    st.warning("Drive deleted.")
                    st.rerun()

        with u2:
            with st.form("upd_elig_form"):
                st.markdown("**Update Eligibility & Cutoff Transparency**")
                cur_depts = [x.strip() for x in str(cur["eligible_departments"] or "").split(",") if x.strip() in dept_codes]
                ed_depts = st.multiselect("Eligible Depts", dept_codes, default=cur_depts)
                ec1, ec2 = st.columns(2)
                ed_cgpa = ec1.number_input("Official Min CGPA", 0.0, 10.0, float(cur["min_cgpa"] or 6.0), 0.1)
                ed_bl = ec2.number_input("Max Active Backlogs", 0, 10, int(cur["max_active_backlogs"] or 0), 1)
                ed_lang = st.text_input("Languages", value=str(cur["required_languages"] or ""))
                ed_sk = st.text_input("Skills", value=str(cur["required_skills"] or ""))
                ed_tools = st.text_input("Tools", value=str(cur["preferred_tools"] or ""))
                ed_subj = st.text_input("Subjects", value=str(cur["relevant_subjects"] or ""))
                ed_off_note = st.text_input("Official Note", value=str(cur["official_cutoff_note"] or ""))
                eh_src = st.selectbox("Historical Source", CUTOFF_SOURCE_TYPES, index=CUTOFF_SOURCE_TYPES.index(cur["historical_cutoff_source"] or "Not Disclosed"))
                eh_cgpa = st.number_input("Historical CGPA (0 = N/A)", 0.0, 10.0, float(cur["historical_cutoff_cgpa"] or 0.0), 0.1)
                eh_note = st.text_input("Historical Note", value=str(cur["historical_cutoff_note"] or ""))
                if st.form_submit_button("Save Eligibility", type="primary"):
                    try:
                        update_eligibility_criteria(
                            sel_did, ed_depts, ed_cgpa, int(ed_bl), ed_lang, ed_sk, ed_tools,
                            ed_subj, ed_off_note, None if eh_cgpa == 0.0 else eh_cgpa, eh_src, eh_note,
                        )
                        st.success("Eligibility criteria updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))


def _tab_offers_apps() -> None:
    render_section_title("Record Placement Offers")
    all_st = list_students_admin()
    comp_df = list_companies()
    years_df = list_academic_years()

    if not all_st.empty and not comp_df.empty:
        smap = {int(r["id"]): f"{r['usn']} — {r['full_name']} ({r['dept_code']})" for _, r in all_st.iterrows()}
        cmap = {int(r["id"]): str(r["name"]) for _, r in comp_df.iterrows()}
        ymap = {r["year_label"]: int(r["id"]) for _, r in years_df.iterrows()}
        with st.form("record_offer_form"):
            o1, o2, o3 = st.columns(3)
            sid = o1.selectbox("Student", list(smap.keys()), format_func=lambda k: smap[k])
            cid = o2.selectbox("Company", list(cmap.keys()), format_func=lambda k: cmap[k])
            yr = o3.selectbox("Academic Year", list(ymap.keys()))
            o4, o5, o6, o7 = st.columns(4)
            role = o4.text_input("Job Role*", placeholder="Software Engineer")
            pkg = o5.number_input("Package (LPA)*", 0.5, 200.0, 8.5, 0.25)
            odt = o6.date_input("Offer Date", value=date.today())
            ost = o7.selectbox("Offer Status", OFFER_STATUSES, index=1)
            if st.form_submit_button("Record Offer", type="primary"):
                try:
                    record_offer(sid, cid, ymap[yr], role, pkg, odt.isoformat(), ost)
                    st.success("Placement offer recorded and student status updated to Placed.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

    offers_df = list_offers_admin()
    st.dataframe(
        offers_df[["id", "usn", "full_name", "dept_code", "company_name", "year_label", "job_role", "package_lpa", "offer_status", "offer_date"]],
        width="stretch",
        hide_index=True,
    )
    if not offers_df.empty:
        del_oid = st.selectbox("Select Offer ID to Remove", offers_df["id"].tolist(), key="del_offer_sel")
        if st.button("Delete Selected Offer"):
            delete_offer(int(del_oid))
            st.warning("Offer deleted and student status refreshed.")
            st.rerun()

    render_section_title("Manage Application Statuses")
    apps_df = list_applications_admin()
    if not apps_df.empty:
        st.dataframe(
            apps_df[["id", "usn", "full_name", "dept_code", "company_name", "job_role", "status", "round_reached", "applied_date"]].head(100),
            width="stretch",
            hide_index=True,
        )
        amap = {int(r["id"]): f"#{int(r['id'])} {r['usn']} → {r['company_name']} ({r['status']})" for _, r in apps_df.iterrows()}
        sel_aid = st.selectbox("Select Application", list(amap.keys()), format_func=lambda k: amap[k], key="adm_app_sel")
        cur_a = apps_df[apps_df["id"] == sel_aid].iloc[0]
        with st.form("upd_app_form"):
            ac1, ac2, ac3 = st.columns([1.0, 1.3, 1.7])
            ast = ac1.selectbox("New Status", APPLICATION_STATUSES, index=APPLICATION_STATUSES.index(cur_a["status"]))
            ard = ac2.text_input("Round Reached", value=str(cur_a["round_reached"]))
            ant = ac3.text_input("Notes", value=str(cur_a["notes"] or ""))
            if st.form_submit_button("Update Application Status", type="primary"):
                update_application_status(sel_aid, ast, ard, ant)
                st.success("Application status updated.")
                st.rerun()


def _tab_announcements_reports_settings() -> None:
    admin_user = st.session_state["admin_user"]

    render_section_title("Manage Announcements")
    with st.form("add_ann_form"):
        t1, t2, t3 = st.columns([2.2, 1.0, 1.0])
        title = t1.text_input("Announcement Title*")
        cat = t2.selectbox("Category", ["Placement Update", "Upcoming Drive", "Result", "Policy", "Workshop"])
        pub = t3.date_input("Date", value=date.today())
        content = st.text_area("Message Content*")
        if st.form_submit_button("Publish Announcement", type="primary"):
            try:
                add_announcement(title, cat, content, pub.isoformat())
                st.success("Announcement published.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    ann_df = list_announcements(active_only=False)
    if not ann_df.empty:
        st.dataframe(ann_df[["id", "title", "category", "published_date"]], width="stretch", hide_index=True)
        rm_id = st.selectbox("Remove Announcement ID", ann_df["id"].tolist(), key="del_ann_id")
        if st.button("Delete Announcement"):
            delete_announcement(int(rm_id))
            st.warning("Announcement removed.")
            st.rerun()

    render_section_title("Quick Export Report")
    rep_type = st.selectbox("Report", [
        "Overall College Placement Report",
        "Department-Wise Placement Report",
        "Company-Wise Recruitment Report",
        "Skills Distribution Report",
        "Salary Analytics Report",
        "Upcoming Recruitment Schedule",
    ], key="adm_rep_type")
    base_name, _, csv_b, pdf_b = generate_report_bundle(rep_type)
    b1, b2 = st.columns(2)
    b1.download_button("⬇ Download CSV", csv_b, f"{base_name}.csv", "text/csv", width="stretch")
    b2.download_button("⬇ Download PDF", pdf_b, f"{base_name}.pdf", "application/pdf", type="primary", width="stretch")

    render_section_title("Administrator Password Settings")
    with st.form("change_pwd_form"):
        cur_p = st.text_input("Current Password", type="password")
        new_p = st.text_input("New Password (min 8 chars)", type="password")
        cnf_p = st.text_input("Confirm New Password", type="password")
        if st.form_submit_button("Update Password"):
            if new_p != cnf_p:
                st.error("New password and confirmation do not match.")
            else:
                ok, msg = change_admin_password(int(admin_user["id"]), cur_p, new_p)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)


def render() -> None:
    if "admin_user" not in st.session_state or st.session_state["admin_user"] is None:
        _render_login()
        return

    user = st.session_state["admin_user"]
    render_page_header(
        "Administrator Management Dashboard",
        f"Signed in as {user['full_name']} ({user['role']}) — manage all students, skills, companies, drives, eligibility cutoffs, offers, and applications.",
        eyebrow="CampusPlacements  •  Authenticated Admin Session",
    )

    top_l, top_r = st.columns([4.0, 1.0])
    with top_r:
        if st.button("Sign Out", width="stretch"):
            st.session_state["admin_user"] = None
            st.rerun()

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Student Records", str(len(list_students_admin())), "Admin-only PII view", "navy")
    with k2:
        render_kpi_card("Companies", str(len(list_companies())), "Active recruiter catalog", "royal")
    with k3:
        render_kpi_card("Drives", str(len(list_drives_full())), "Upcoming, active & completed", "sky")
    with k4:
        render_kpi_card("Recorded Offers", str(len(list_offers_admin())), "Synced to public analytics", "success")

    tabs = st.tabs([
        "Students",
        "Student Skills",
        "Companies",
        "Drives & Eligibility",
        "Offers & Applications",
        "Announcements & Settings",
    ])
    with tabs[0]:
        _tab_students()
    with tabs[1]:
        _tab_skills()
    with tabs[2]:
        _tab_companies()
    with tabs[3]:
        _tab_drives()
    with tabs[4]:
        _tab_offers_apps()
    with tabs[5]:
        _tab_announcements_reports_settings()
