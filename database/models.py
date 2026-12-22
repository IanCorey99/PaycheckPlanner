
"""
Paycheck Planner - Database Models

Defines the SQLite database location and database tables.
Personal financial information is stored outside the project folder.
"""

import os
import sqlite3
from pathlib import Path


def get_data_directory() -> Path:
    """Return the appropriate private application data directory."""

    # Allows tests or users to choose a custom database location.
    custom_directory = os.environ.get("PAYCHECK_PLANNER_DATA_DIR")

    if custom_directory:
        directory = Path(custom_directory)

    elif os.name == "nt":
        # Windows
        local_app_data = os.environ.get("LOCALAPPDATA")

        if local_app_data:
            directory = Path(local_app_data) / "PaycheckPlanner"
        else:
            directory = Path.home() / "AppData" / "Local" / "PaycheckPlanner"

    elif os.name == "posix" and Path.home().joinpath("Library").exists():
        # macOS
        directory = (
            Path.home()
            / "Library"
            / "Application Support"
            / "PaycheckPlanner"
        )

    else:
        # Linux and other systems
        directory = (
            Path.home()
            / ".local"
            / "share"
            / "PaycheckPlanner"
        )

    directory.mkdir(parents=True, exist_ok=True)

    return directory


def get_database_path() -> Path:
    """Return the full path to the SQLite database."""

    return get_data_directory() / "paycheck_planner.db"


SCHEMA = """
CREATE TABLE IF NOT EXISTS pay_schedule (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    amount_cents INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    frequency TEXT NOT NULL,
    second_pay_day INTEGER,
    custom_interval INTEGER
);

CREATE TABLE IF NOT EXISTS additional_income (
    id INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    income_date TEXT NOT NULL,
    income_type TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    first_due_date TEXT NOT NULL,
    recurrence TEXT NOT NULL,
    interval_months INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS bill_paid_dates (
    bill_id INTEGER NOT NULL,
    due_date TEXT NOT NULL,
    PRIMARY KEY (bill_id, due_date),
    FOREIGN KEY (bill_id)
        REFERENCES bills(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS allocation_overrides (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_definition_id INTEGER NOT NULL,
    bill_due_date TEXT NOT NULL,
    income_type TEXT NOT NULL,
    income_reference TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    UNIQUE (
        bill_definition_id,
        bill_due_date,
        income_type,
        income_reference
    ),
    FOREIGN KEY (bill_definition_id)
        REFERENCES bills(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS app_settings (
    setting_key TEXT PRIMARY KEY,
    setting_value TEXT NOT NULL
);
"""


def create_database(db_path=None) -> Path:
    """Create the database and its tables if they do not exist."""

    path = Path(db_path) if db_path else get_database_path()

    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path)

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA)
        connection.commit()
    finally:
        connection.close()

    return path
