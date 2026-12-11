"""MySQL connection helper. Every query in the project goes through cursor(),
always with %s placeholders (never string formatting) to prevent SQL injection."""
import re
from contextlib import contextmanager

import mysql.connector
from mysql.connector import errorcode

from .config import db_config
from .errors import SMSError


def get_connection(with_database=True):
    cfg = db_config()
    if not with_database:
        cfg.pop("database")
    return mysql.connector.connect(**cfg)


def _friendly(err):
    if err.errno == errorcode.ER_DUP_ENTRY:
        m = re.search(r"Duplicate entry '(.*)' for key", err.msg or "")
        return f"A record with this value already exists ({m.group(1)})." if m else "Duplicate value."
    if err.errno in (errorcode.ER_NO_REFERENCED_ROW_2, errorcode.ER_ROW_IS_REFERENCED_2):
        return "This record is linked to another record (student/course not found or in use)."
    if err.errno in (3819, 4025):  # CHECK constraint failed (MySQL / MariaDB)
        return "The value breaks a database rule (for example marks must be 0-100)."
    return err.msg or "Database error."


@contextmanager
def cursor(commit=False):
    """with cursor(commit=True) as cur: cur.execute(...)  -> rows come back as dicts."""
    try:
        conn = get_connection()
    except mysql.connector.Error as err:
        raise SMSError(f"Cannot connect to MySQL: {err.msg}. Check your .env settings.") from err
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
        if commit:
            conn.commit()
    except mysql.connector.IntegrityError as err:
        conn.rollback()
        raise SMSError(_friendly(err)) from err
    except mysql.connector.DatabaseError as err:
        conn.rollback()
        if err.errno in (3819, 4025):
            raise SMSError(_friendly(err)) from err
        raise
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
