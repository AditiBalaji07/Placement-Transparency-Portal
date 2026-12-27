"""Reusable input validation helpers for forms and repository writes."""

from __future__ import annotations

import re
from datetime import date

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
USN_RE = re.compile(r"^[A-Za-z0-9\-]{5,20}$")


def validate_non_empty(value: str, field_name: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValueError(f"{field_name} is required.")
    return cleaned


def validate_usn(usn: str) -> str:
    cleaned = validate_non_empty(usn, "USN").upper()
    if not USN_RE.match(cleaned):
        raise ValueError("USN must be 5–20 alphanumeric characters (hyphens allowed).")
    return cleaned


def validate_email(email: str) -> str:
    cleaned = validate_non_empty(email, "Email").lower()
    if not EMAIL_RE.match(cleaned):
        raise ValueError("Please enter a valid email address.")
    return cleaned


def validate_cgpa(value: float | None, field_name: str = "CGPA", required: bool = True) -> float | None:
    if value is None:
        if required:
            raise ValueError(f"{field_name} is required.")
        return None
    val = float(value)
    if val < 0.0 or val > 10.0:
        raise ValueError(f"{field_name} must be between 0.0 and 10.0.")
    return round(val, 2)


def validate_percentage(value: float | None, field_name: str = "Percentage") -> float | None:
    if value is None:
        return None
    val = float(value)
    if val < 0.0 or val > 100.0:
        raise ValueError(f"{field_name} must be between 0 and 100.")
    return round(val, 2)


def validate_non_negative_int(value: int | None, field_name: str) -> int | None:
    if value is None:
        return None
    val = int(value)
    if val < 0:
        raise ValueError(f"{field_name} cannot be negative.")
    return val


def validate_package(value: float | None, field_name: str = "Salary Package (LPA)", positive_required: bool = True) -> float | None:
    if value is None:
        if positive_required:
            raise ValueError(f"{field_name} is required.")
        return None
    val = float(value)
    if positive_required and val <= 0:
        raise ValueError(f"{field_name} must be greater than 0.")
    if not positive_required and val < 0:
        raise ValueError(f"{field_name} cannot be negative.")
    return round(val, 2)


def validate_date_order(start_date: str | date | None, end_date: str | date | None, start_label: str, end_label: str) -> None:
    if not start_date or not end_date:
        return
    s = start_date if isinstance(start_date, date) else date.fromisoformat(str(start_date))
    e = end_date if isinstance(end_date, date) else date.fromisoformat(str(end_date))
    if e < s:
        raise ValueError(f"{end_label} cannot be earlier than {start_label}.")
