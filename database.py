import json
import sqlite3
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        db = get_db()
        db.execute(
            """CREATE TABLE IF NOT EXISTS calculations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                financial_year TEXT NOT NULL,
                annual_income REAL NOT NULL,
                deductions_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        db.commit()


def _serialize(row):
    if row is None:
        return None
    record = dict(row)
    record["deductions"] = json.loads(record.pop("deductions_json"))
    record["result"] = json.loads(record.pop("result_json"))
    return record


def list_calculations(limit=20):
    rows = get_db().execute(
        "SELECT * FROM calculations ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    return [_serialize(row) for row in rows]


def get_calculation(calculation_id):
    row = get_db().execute(
        "SELECT * FROM calculations WHERE id = ?", (calculation_id,)
    ).fetchone()
    return _serialize(row)
