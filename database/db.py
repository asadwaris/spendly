import datetime
import os
import sqlite3

from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "expense_tracker.db",
)


def get_db():
    """Open a SQLite connection with row access by name and FK enforcement."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables if they do not already exist."""
    conn = get_db()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_expenses_user_date
                ON expenses (user_id, date);
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_db():
    """Insert sample dev data. Does nothing if users already exist."""
    conn = get_db()
    try:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return

        # pbkdf2 is explicit: werkzeug's default (scrypt) is unavailable on
        # Pythons built without hashlib.scrypt (e.g. the venv's 3.9).
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (
                "Demo User",
                "demo@spendly.com",
                generate_password_hash("demo123", method="pbkdf2:sha256"),
            ),
        )
        user_id = cursor.lastrowid

        # Spread dates across the current month, never past today.
        today = datetime.date.today()
        first_of_month = today.replace(day=1)

        def month_date(day_offset):
            return first_of_month.replace(
                day=min(day_offset, today.day)
            ).isoformat()

        sample_expenses = [
            (user_id, 450.00, "Food", month_date(1), "Groceries"),
            (user_id, 120.00, "Transport", month_date(3), "Metro card top-up"),
            (user_id, 800.00, "Bills", month_date(5), "Electricity bill"),
            (user_id, 600.00, "Health", month_date(8), "Pharmacy"),
            (user_id, 250.00, "Entertainment", month_date(11), "Movie tickets"),
            (user_id, 1999.00, "Shopping", month_date(14), "Headphones"),
            (user_id, 350.00, "Food", month_date(17), "Dinner out"),
            (user_id, 150.00, "Other", month_date(20), "Miscellaneous"),
        ]
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            sample_expenses,
        )
        conn.commit()
    finally:
        conn.close()
