"""Administrator authentication using salted PBKDF2-HMAC-SHA256 password hashing."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from pathlib import Path

from db.database import db_session

ITERATIONS = 120_000


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password with a per-user random salt using PBKDF2-HMAC-SHA256."""
    if not password:
        raise ValueError("Password cannot be empty.")
    salt_hex = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        ITERATIONS,
    ).hex()
    return f"pbkdf2_sha256${ITERATIONS}${salt_hex}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    try:
        scheme, iter_str, salt_hex, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        actual_hex = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            iterations,
        ).hex()
        return hmac.compare_digest(actual_hex, expected_hex)
    except (ValueError, TypeError):
        return False


def ensure_default_admin(username: str, password: str, full_name: str = "Placement Officer", db_path: Path | None = None) -> None:
    """Create the default administrator account if no admin user exists yet."""
    with db_session(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM admin_users").fetchone()[0]
        if count == 0:
            conn.execute(
                """
                INSERT INTO admin_users (username, password_hash, full_name, role)
                VALUES (?, ?, ?, ?)
                """,
                (username.strip().lower(), hash_password(password), full_name, "Placement Administrator"),
            )


def authenticate_admin(username: str, password: str, db_path: Path | None = None) -> dict | None:
    """Authenticate an administrator by username and password. Returns user info dict or None."""
    clean_user = (username or "").strip().lower()
    if not clean_user or not password:
        return None
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, full_name, role FROM admin_users WHERE username = ?",
            (clean_user,),
        ).fetchone()
        if row and verify_password(password, row["password_hash"]):
            return {
                "id": row["id"],
                "username": row["username"],
                "full_name": row["full_name"],
                "role": row["role"],
            }
    return None


def change_admin_password(admin_id: int, current_password: str, new_password: str, db_path: Path | None = None) -> tuple[bool, str]:
    """Safely update an admin password after verifying the current one."""
    if len(new_password or "") < 8:
        return False, "New password must be at least 8 characters long."
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT password_hash FROM admin_users WHERE id = ?",
            (admin_id,),
        ).fetchone()
        if not row or not verify_password(current_password, row["password_hash"]):
            return False, "Current password is incorrect."
        conn.execute(
            "UPDATE admin_users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), admin_id),
        )
    return True, "Password updated successfully."
