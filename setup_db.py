#!/usr/bin/env python3
"""Creates the database, tables and the default admin user.

    python setup_db.py            # create (safe to re-run)
    python setup_db.py --seed     # also load sample students/courses/marks
    python setup_db.py --reset    # DROP the database first (deletes all data!)
"""
import argparse
import sys
from pathlib import Path

import mysql.connector

from sms import auth, seed
from sms.config import db_config
from sms.db import get_connection

SCHEMA = Path(__file__).resolve().parent / "sql" / "schema.sql"


def split_sql(text):
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def init_database(reset=False, load_seed=False, quiet=False):
    name = db_config()["database"]
    conn = get_connection(with_database=False)
    cur = conn.cursor()
    if reset:
        cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    cur.execute(f"USE `{name}`")
    for statement in split_sql(SCHEMA.read_text(encoding="utf-8")):
        cur.execute(statement)
    conn.commit()
    cur.close()
    conn.close()

    created = auth.ensure_default_admin()
    if load_seed:
        seed.run()
    if not quiet:
        print(f"Database '{name}' is ready.")
        if created:
            print(f"Default login -> username: {auth.DEFAULT_USER}  password: {auth.DEFAULT_PASSWORD}"
                  "  (change it after first login)")
        if load_seed:
            print("Sample data loaded (12 students, 6 courses).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--seed", action="store_true", help="load sample data")
    ap.add_argument("--reset", action="store_true", help="drop the database first")
    args = ap.parse_args()
    try:
        init_database(reset=args.reset, load_seed=args.seed)
    except mysql.connector.Error as err:
        print(f"MySQL error: {err.msg}\nCheck DB_HOST / DB_USER / DB_PASSWORD in your .env file.")
        sys.exit(1)
