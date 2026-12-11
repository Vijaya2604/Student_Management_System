"""Login for staff. Passwords are never stored in plain text: PBKDF2-HMAC-SHA256
with a random salt per user."""
import hashlib
import hmac
import os

from .db import cursor
from .errors import SMSError

ITERATIONS = 200_000
DEFAULT_USER, DEFAULT_PASSWORD = "admin", "admin123"


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        iterations, salt, digest = stored.split("$")
        new = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations))
    except ValueError:
        return False
    return hmac.compare_digest(new.hex(), digest)


def _check_new_password(password):
    if len(password) < 6:
        raise SMSError("Password must be at least 6 characters.")


def create_user(username, password):
    username = username.strip()
    if not username:
        raise SMSError("Username is required.")
    _check_new_password(password)
    with cursor(commit=True) as cur:
        cur.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, hash_password(password)))


def login(username, password):
    with cursor() as cur:
        cur.execute("SELECT password_hash FROM users WHERE username = %s", (username.strip(),))
        row = cur.fetchone()
    return bool(row) and verify_password(password, row["password_hash"])


def change_password(username, old_password, new_password):
    if not login(username, old_password):
        raise SMSError("Current password is incorrect.")
    _check_new_password(new_password)
    with cursor(commit=True) as cur:
        cur.execute("UPDATE users SET password_hash = %s WHERE username = %s",
                    (hash_password(new_password), username))


def ensure_default_admin():
    """Creates admin/admin123 on first run. Change it from the menu!"""
    with cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM users")
        if cur.fetchone()["n"]:
            return False
    create_user(DEFAULT_USER, DEFAULT_PASSWORD)
    return True
