import os
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(sql, args=()):
    with closing(sqlite3.connect(os.getenv("DB", str(ROOT / "rm.db")))) as con:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute(sql, args).fetchall()]
        con.commit()
        return rows


def create_tables():
    run("CREATE TABLE IF NOT EXISTS customers (id TEXT PRIMARY KEY, "
        "name TEXT, age INT, dependents INT, do_not_contact INT)")
    run("CREATE TABLE IF NOT EXISTS policies (id TEXT PRIMARY KEY, "
        "customer_id TEXT, type TEXT, premium INT, end_date TEXT)")
    run("CREATE TABLE IF NOT EXISTS interactions (id TEXT PRIMARY KEY, "
        "customer_id TEXT, day TEXT, kind TEXT, text TEXT, status TEXT, "
        "due TEXT)")
    run("CREATE TABLE IF NOT EXISTS lessons (id INTEGER PRIMARY KEY, "
        "rm_id TEXT, lesson TEXT)")
    run("CREATE TABLE IF NOT EXISTS outbox (id INTEGER PRIMARY KEY, "
        "rm_id TEXT, customer_id TEXT, action TEXT, message TEXT)")


def get_lessons(rm_id):
    rows = run("SELECT lesson FROM lessons WHERE rm_id = ? "
               "ORDER BY id DESC LIMIT 5", (rm_id,))
    return [r["lesson"] for r in reversed(rows)]
