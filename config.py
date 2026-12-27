"""Application-wide configuration and constants for CampusPlacements."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "campus_placements.db"

APP_TITLE = "CampusPlacements"
APP_SUBTITLE = "College Placement Transparency & Career Insights Portal"
INSTITUTION_NAME = "Demo Institute of Technology"
DEMO_BADGE_TEXT = "DEMONSTRATION DATA"
DEMO_DISCLAIMER = (
    "All student records, company visits, salary packages, eligibility rules, "
    "and historical cutoffs shown in this portal are synthetic DEMONSTRATION DATA "
    "generated for academic presentation. They do not represent actual college statistics."
)

# Color Palette: Modern Navy Blue, White, and Light Blue
COLORS = {
    "navy": "#0B2545",
    "navy_mid": "#13315C",
    "royal": "#1D63B8",
    "sky": "#4A90E2",
    "ice": "#EAF2FB",
    "ice_soft": "#F4F7FB",
    "white": "#FFFFFF",
    "border": "#D6E2F0",
    "text": "#172B4D",
    "muted": "#5A6E85",
    "success": "#0E7A5F",
    "success_bg": "#E6F5F0",
    "warning": "#B45309",
    "warning_bg": "#FEF3C7",
    "danger": "#B42318",
    "danger_bg": "#FEE4E2",
    "info": "#175CD3",
    "info_bg": "#EFF8FF",
}

CHART_PALETTE = [
    "#0B2545",
    "#1D63B8",
    "#4A90E2",
    "#0E7A5F",
    "#2B6CB0",
    "#639FAB",
    "#D97706",
    "#64748B",
]

DEPARTMENTS = [
    ("CS", "Computer Science & Engineering"),
    ("AI & DS", "Artificial Intelligence & Data Science"),
    ("AI & ML", "Artificial Intelligence & Machine Learning"),
    ("ECE", "Electronics & Communication Engineering"),
    ("EEE", "Electrical & Electronics Engineering"),
    ("IEM", "Industrial Engineering & Management"),
    ("MECH", "Mechanical Engineering"),
    ("CIVIL", "Civil Engineering"),
]

SKILL_CATEGORIES = [
    "Programming Language",
    "Technical Skill",
    "Tool & Technology",
    "Soft Skill",
]

DRIVE_STATUSES = ["Upcoming", "Active", "Completed"]

APPLICATION_STATUSES = [
    "Applied",
    "Shortlisted",
    "Interviewed",
    "Selected",
    "Rejected",
    "Withdrawn",
]

OFFER_STATUSES = ["Offered", "Accepted", "Declined"]

CUTOFF_SOURCE_TYPES = [
    "Official Requirement",
    "Historical Shortlist",
    "Estimated / Unverified",
    "Not Disclosed",
]

DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "CampusAdmin@2026"
