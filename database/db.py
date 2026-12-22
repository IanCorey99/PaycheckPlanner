
"""
Paycheck Planner - Database Operations

Handles saving, loading, updating, and deleting financial data.
"""

import sqlite3
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from database.models import create_database, get_database_path


def to_cents(amount) -> int:
    """Convert a dollar amount into integer cents."""

    value = Decimal(str(amount))

    if not value.is_finite():
        raise ValueError("Amount must be a finite number.")

    if value < 0:
        raise ValueError("Amount cannot be negative.")

    return int(
        (value * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def from_cents(cents: int) -> Decimal:
    """Convert integer cents into a dollar amount."""

    return Decimal(cents) / Decimal("100")


class Database:
    """Provides access to the Paycheck Planner database."""

    def __init__(self, db_path=None):
        self.db_path = db_path or get_database_path()
        create_database(self.db_path)

    def connect(self):
        """Open a database connection."""

        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    # --------------------------------------------------
    # PAY SCHEDULE
    # --------------------------------------------------

    def save_pay_schedule(
        self,
        amount,
        start_date,
        frequency,
        second_pay_day=None,
        custom_interval=None
    ):
        """Save or replace the regular paycheck schedule."""

        amount_cents = to_cents(amount)

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO pay_schedule (
                    id,
                    amount_cents,
                    start_date,
                    frequency,
                    second_pay_day,
                    custom_interval
                )
                VALUES (1, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    amount_cents = excluded.amount_cents,
                    start_date = excluded.start_date,
                    frequency = excluded.frequency,
                    second_pay_day = excluded.second_pay_day,
                    custom_interval = excluded.custom_interval
                """,
                (
                    amount_cents,
                    start_date.isoformat(),
                    frequency,
                    second_pay_day,
                    custom_interval
                )
            )

    def get_pay_schedule(self):
        """Load the saved paycheck schedule."""

        with self.connect() as connection:
            row = connection.execute(
                "SELECT * FROM pay_schedule WHERE id = 1"
            ).fetchone()

        if row is None:
            return None

        return {
            "amount": from_cents(row["amount_cents"]),
            "start_date": date.fromisoformat(row["start_date"]),
            "frequency": row["frequency"],
            "second_pay_day": row["second_pay_day"],
            "custom_interval": row["custom_interval"]
        }

    # --------------------------------------------------
    # ADDITIONAL INCOME
    # --------------------------------------------------

    def add_income(
        self,
        description,
        amount,
        income_date,
        income_type="other",
        status="expected"
    ):
        """Add a dated additional income event."""

        amount_cents = to_cents(amount)

        if not description.strip():
            raise ValueError("Income description cannot be empty.")

        if status not in ("expected", "confirmed"):
            raise ValueError("Invalid income status.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO additional_income (
                    description,
                    amount_cents,
                    income_date,
                    income_type,
                    status
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    description.strip(),
                    amount_cents,
                    income_date.isoformat(),
                    income_type,
                    status
                )
            )

            return cursor.lastrowid

    def get_income(self):
        """Return all additional income, ordered by date."""

        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM additional_income
                ORDER BY income_date, id
                """
            ).fetchall()

        return [
            {
                "id": row["id"],
                "description": row["description"],
                "amount": from_cents(row["amount_cents"]),
                "income_date": date.fromisoformat(row["income_date"]),
                "income_type": row["income_type"],
                "status": row["status"]
            }
            for row in rows
        ]

    def update_income(
        self,
        income_id,
        description,
        amount,
        income_date,
        income_type,
        status
    ):
        """Update an existing additional income event."""

        amount_cents = to_cents(amount)

        if not description.strip():
            raise ValueError("Income description cannot be empty.")

        if status not in ("expected", "confirmed"):
            raise ValueError("Invalid income status.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE additional_income
                SET description = ?,
                    amount_cents = ?,
                    income_date = ?,
                    income_type = ?,
                    status = ?
                WHERE id = ?
                """,
                (
                    description.strip(),
                    amount_cents,
                    income_date.isoformat(),
                    income_type,
                    status,
                    income_id
                )
            )

            return cursor.rowcount > 0

    def delete_income(self, income_id):
        """Delete an additional income event."""

        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM additional_income WHERE id = ?",
                (income_id,)
            )

            return cursor.rowcount > 0

    # --------------------------------------------------
    # BILLS
    # --------------------------------------------------

    def add_bill(
        self,
        name,
        amount,
        first_due_date,
        recurrence="monthly",
        interval_months=1
    ):
        """Add a recurring or one-time bill."""

        amount_cents = to_cents(amount)

        if not name.strip():
            raise ValueError("Bill name cannot be empty.")

        if recurrence not in (
            "once", "monthly", "quarterly", "yearly", "custom"
        ):
            raise ValueError("Invalid bill recurrence.")

        if (
            isinstance(interval_months, bool)
            or not isinstance(interval_months, int)
            or interval_months < 1
        ):
            raise ValueError("Interval months must be a positive integer.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO bills (
                    name,
                    amount_cents,
                    first_due_date,
                    recurrence,
                    interval_months
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    name.strip(),
                    amount_cents,
                    first_due_date.isoformat(),
                    recurrence,
                    interval_months
                )
            )

            return cursor.lastrowid

    def get_bills(self):
        """Return all saved bills."""

        with self.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM bills ORDER BY first_due_date, id"
            ).fetchall()

        return [
            {
                "id": row["id"],
                "name": row["name"],
                "amount": from_cents(row["amount_cents"]),
                "first_due_date": date.fromisoformat(
                    row["first_due_date"]
                ),
                "recurrence": row["recurrence"],
                "interval_months": row["interval_months"]
            }
            for row in rows
        ]

    def update_bill(
        self,
        bill_id,
        name,
        amount,
        first_due_date,
        recurrence,
        interval_months=1
    ):
        """Update a saved bill."""

        amount_cents = to_cents(amount)

        if not name.strip():
            raise ValueError("Bill name cannot be empty.")

        if recurrence not in (
            "once", "monthly", "quarterly", "yearly", "custom"
        ):
            raise ValueError("Invalid bill recurrence.")

        if (
            isinstance(interval_months, bool)
            or not isinstance(interval_months, int)
            or interval_months < 1
        ):
            raise ValueError("Interval months must be a positive integer.")

        with self.connect() as connection:
            cursor = connection.execute(
                """
                UPDATE bills
                SET name = ?,
                    amount_cents = ?,
                    first_due_date = ?,
                    recurrence = ?,
                    interval_months = ?
                WHERE id = ?
                """,
                (
                    name.strip(),
                    amount_cents,
                    first_due_date.isoformat(),
                    recurrence,
                    interval_months,
                    bill_id
                )
            )

            return cursor.rowcount > 0

    def delete_bill(self, bill_id):
        """Delete a bill and its associated payment history."""

        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM bills WHERE id = ?",
                (bill_id,)
            )

            return cursor.rowcount > 0

    # --------------------------------------------------
    # BILL PAYMENT HISTORY
    # --------------------------------------------------

    def mark_bill_paid(self, bill_id, due_date):
        """Mark a specific bill occurrence as paid."""

        with self.connect() as connection:
            bill = connection.execute(
                "SELECT id FROM bills WHERE id = ?",
                (bill_id,)
            ).fetchone()

            if bill is None:
                return False

            connection.execute(
                """
                INSERT OR IGNORE INTO bill_paid_dates (
                    bill_id,
                    due_date
                )
                VALUES (?, ?)
                """,
                (bill_id, due_date.isoformat())
            )

        return True

    def mark_bill_unpaid(self, bill_id, due_date):
        """Remove the paid status from a bill occurrence."""

        with self.connect() as connection:
            cursor = connection.execute(
                """
                DELETE FROM bill_paid_dates
                WHERE bill_id = ? AND due_date = ?
                """,
                (bill_id, due_date.isoformat())
            )

            return cursor.rowcount > 0

    def get_paid_dates(self, bill_id):
        """Return all dates marked as paid for a bill."""

        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT due_date FROM bill_paid_dates
                WHERE bill_id = ?
                ORDER BY due_date
                """
            , (bill_id,)).fetchall()

        return [
            date.fromisoformat(row["due_date"])
            for row in rows
        ]

    # --------------------------------------------------
    # MANUAL ALLOCATION OVERRIDES
    # --------------------------------------------------

    def save_allocation_override(
        self,
        bill_id,
        bill_due_date,
        income_type,
        income_reference,
        amount
    ):
        """Save or update a manual allocation adjustment."""

        amount_cents = to_cents(amount)

        if amount_cents <= 0:
            raise ValueError("Allocation amount must be greater than zero.")

        if income_type not in ("paycheck", "additional"):
            raise ValueError("Invalid income type.")

        if not str(income_reference).strip():
            raise ValueError("Income reference cannot be empty.")

        with self.connect() as connection:
            bill = connection.execute(
                "SELECT id FROM bills WHERE id = ?",
                (bill_id,)
            ).fetchone()

            if bill is None:
                raise ValueError("Bill does not exist.")

            connection.execute(
                """
                INSERT INTO allocation_overrides (
                    bill_definition_id,
                    bill_due_date,
                    income_type,
                    income_reference,
                    amount_cents
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (
                    bill_definition_id,
                    bill_due_date,
                    income_type,
                    income_reference
                )
                DO UPDATE SET
                    amount_cents = excluded.amount_cents
                """,
                (
                    bill_id,
                    bill_due_date.isoformat(),
                    income_type,
                    str(income_reference).strip(),
                    amount_cents
                )
            )

    def get_allocation_overrides(
        self,
        bill_id=None,
        bill_due_date=None
    ):
        """Retrieve saved manual allocation adjustments."""

        query = "SELECT * FROM allocation_overrides WHERE 1=1"
        parameters = []

        if bill_id is not None:
            query += " AND bill_definition_id = ?"
            parameters.append(bill_id)

        if bill_due_date is not None:
            query += " AND bill_due_date = ?"
            parameters.append(bill_due_date.isoformat())

        query += " ORDER BY bill_due_date, id"

        with self.connect() as connection:
            rows = connection.execute(
                query,
                parameters
            ).fetchall()

        return [
            {
                "id": row["id"],
                "bill_id": row["bill_definition_id"],
                "bill_due_date": date.fromisoformat(
                    row["bill_due_date"]
                ),
                "income_type": row["income_type"],
                "income_reference": row["income_reference"],
                "amount": from_cents(row["amount_cents"])
            }
            for row in rows
        ]

    def delete_allocation_override(
        self,
        bill_id,
        bill_due_date,
        income_type,
        income_reference
    ):
        """Delete one saved manual allocation adjustment."""

        with self.connect() as connection:
            cursor = connection.execute(
                """
                DELETE FROM allocation_overrides
                WHERE bill_definition_id = ?
                  AND bill_due_date = ?
                  AND income_type = ?
                  AND income_reference = ?
                """,
                (
                    bill_id,
                    bill_due_date.isoformat(),
                    income_type,
                    str(income_reference)
                )
            )

            return cursor.rowcount > 0

    def delete_bill_allocation_overrides(
        self,
        bill_id,
        bill_due_date
    ):
        """Remove all manual adjustments for one bill occurrence."""

        with self.connect() as connection:
            cursor = connection.execute(
                """
                DELETE FROM allocation_overrides
                WHERE bill_definition_id = ?
                  AND bill_due_date = ?
                """,
                (bill_id, bill_due_date.isoformat())
            )

            return cursor.rowcount

    # --------------------------------------------------
    # APPLICATION SETTINGS
    # --------------------------------------------------

    def save_setting(self, key, value):
        """Save an application setting."""

        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO app_settings (setting_key, setting_value)
                VALUES (?, ?)
                ON CONFLICT(setting_key) DO UPDATE SET
                    setting_value = excluded.setting_value
                """,
                (key, str(value))
            )

    def get_setting(self, key, default=None):
        """Retrieve an application setting."""

        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT setting_value FROM app_settings
                WHERE setting_key = ?
                """,
                (key,)
            ).fetchone()

        return row["setting_value"] if row else default
