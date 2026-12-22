
"""
Paycheck Planner - Repository

Connects the SQLite database to the budgeting engines.

Loads saved database records into the Python dataclasses
used by the paycheck scheduler, bill manager, and allocation engine.
"""

from database.db import Database

from core.paycheck_scheduler import PaySchedule
from core.allocation_engine import IncomeEvent
from core.bill_manager import BillDefinition


class Repository:
    """Loads and saves application data for the budgeting engines."""

    def __init__(self, database=None):
        self.database = database or Database()

    # --------------------------------------------------
    # PAY SCHEDULE
    # --------------------------------------------------

    def load_pay_schedule(self):
        """Load the saved schedule as a PaySchedule object."""

        saved = self.database.get_pay_schedule()

        if saved is None:
            return None

        return PaySchedule(
            amount=saved["amount"],
            start_date=saved["start_date"],
            frequency=saved["frequency"],
            second_pay_day=saved["second_pay_day"],
            custom_interval=saved["custom_interval"]
        )

    def save_pay_schedule(self, schedule):
        """Save a PaySchedule object to the database."""

        self.database.save_pay_schedule(
            amount=schedule.amount,
            start_date=schedule.start_date,
            frequency=schedule.frequency,
            second_pay_day=schedule.second_pay_day,
            custom_interval=schedule.custom_interval
        )

    # --------------------------------------------------
    # ADDITIONAL INCOME
    # --------------------------------------------------

    def load_additional_income(self):
        """Load saved additional income as IncomeEvent objects."""

        saved_income = self.database.get_income()

        return [
            IncomeEvent(
                id=item["id"],
                description=item["description"],
                amount=item["amount"],
                income_date=item["income_date"],
                income_type=item["income_type"],
                status=item["status"]
            )
            for item in saved_income
        ]

    def add_additional_income(
        self,
        description,
        amount,
        income_date,
        income_type="other",
        status="expected"
    ):
        """Save a new additional income event."""

        return self.database.add_income(
            description=description,
            amount=amount,
            income_date=income_date,
            income_type=income_type,
            status=status
        )

    def delete_additional_income(self, income_id):
        """
        Delete an additional income event and its manual
        allocation overrides.

        Returns:
            True if the income event was deleted.
            False if the income event did not exist.
        """

        deleted = self.database.delete_income(income_id)

        if not deleted:
            return False

        # Remove manual allocation overrides that reference
        # this additional income event.
        overrides = self.database.get_allocation_overrides()

        for override in overrides:
            if (
                override["income_type"] == "additional"
                and override["income_reference"] == str(income_id)
            ):
                self.database.delete_allocation_override(
                    bill_id=override["bill_id"],
                    bill_due_date=override["bill_due_date"],
                    income_type=override["income_type"],
                    income_reference=override["income_reference"]
                )

        return True

    # --------------------------------------------------
    # BILLS
    # --------------------------------------------------

    def load_bills(self):
        """Load saved bills as BillDefinition objects."""

        saved_bills = self.database.get_bills()

        bill_definitions = []

        for item in saved_bills:
            paid_dates = self.database.get_paid_dates(item["id"])

            bill_definitions.append(
                BillDefinition(
                    id=item["id"],
                    name=item["name"],
                    amount=item["amount"],
                    first_due_date=item["first_due_date"],
                    recurrence=item["recurrence"],
                    interval_months=item["interval_months"],
                    paid_dates=set(paid_dates)
                )
            )

        return bill_definitions

    def add_bill(
        self,
        name,
        amount,
        first_due_date,
        recurrence="monthly",
        interval_months=1
    ):
        """Save a new bill."""

        return self.database.add_bill(
            name=name,
            amount=amount,
            first_due_date=first_due_date,
            recurrence=recurrence,
            interval_months=interval_months
        )

    def delete_bill(self, bill_id):
        """
        Delete a bill and its associated records.

        The database automatically removes its payment history
        and manual allocation overrides.

        Returns:
            True if the bill was deleted.
            False if the bill did not exist.
        """

        return self.database.delete_bill(bill_id)

    # --------------------------------------------------
    # BILL PAYMENT STATUS
    # --------------------------------------------------

    def mark_bill_paid(self, bill_id, due_date):
        """Mark a bill occurrence as paid."""

        return self.database.mark_bill_paid(
            bill_id,
            due_date
        )

    def mark_bill_unpaid(self, bill_id, due_date):
        """Mark a bill occurrence as unpaid."""

        return self.database.mark_bill_unpaid(
            bill_id,
            due_date
        )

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
        """Save a manual allocation adjustment."""

        return self.database.save_allocation_override(
            bill_id,
            bill_due_date,
            income_type,
            income_reference,
            amount
        )

    def load_allocation_overrides(
        self,
        bill_id=None,
        bill_due_date=None
    ):
        """Load saved manual allocation adjustments."""

        return self.database.get_allocation_overrides(
            bill_id,
            bill_due_date
        )

    def delete_allocation_override(
        self,
        bill_id,
        bill_due_date,
        income_type,
        income_reference
    ):
        """Delete a manual allocation adjustment."""

        return self.database.delete_allocation_override(
            bill_id,
            bill_due_date,
            income_type,
            income_reference
        )

    def clear_bill_allocation_overrides(
        self,
        bill_id,
        bill_due_date
    ):
        """Clear all manual adjustments for a bill occurrence."""

        return self.database.delete_bill_allocation_overrides(
            bill_id,
            bill_due_date
        )

    # --------------------------------------------------
    # LOAD ALL FORECAST DATA
    # --------------------------------------------------

    def load_forecast_inputs(self):
        """
        Load all saved information needed to build a forecast.

        Returns:
            Dictionary containing:
            - pay_schedule
            - additional_incomes
            - bill_definitions
            - allocation_overrides
        """

        return {
            "pay_schedule": self.load_pay_schedule(),
            "additional_incomes": self.load_additional_income(),
            "bill_definitions": self.load_bills(),
            "allocation_overrides": self.load_allocation_overrides()
        }
