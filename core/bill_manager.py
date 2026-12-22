
"""
Paycheck Planner - Bill Manager

Manages recurring bills and one-time expenses.

Supported recurrence types:
- once: One-time expense
- monthly: Every month
- quarterly: Every 3 months
- yearly: Every 12 months
- custom: Every specified number of months

Generates bill occurrences for the forecast period.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from core.allocation_engine import Bill, money


@dataclass
class BillDefinition:
    """Stores the information for a recurring or one-time bill."""

    id: int
    name: str
    amount: Decimal
    first_due_date: date
    recurrence: str = "monthly"
    interval_months: int = 1
    paid_dates: set[date] = field(default_factory=set)

    def __post_init__(self):
        self.amount = money(self.amount)

        if self.amount <= Decimal("0.00"):
            raise ValueError("Bill amount must be greater than zero.")

        if not self.name.strip():
            raise ValueError("Bill name cannot be empty.")

        if self.recurrence not in (
            "once",
            "monthly",
            "quarterly",
            "yearly",
            "custom"
        ):
            raise ValueError("Invalid bill recurrence.")

        if self.recurrence == "quarterly":
            self.interval_months = 3

        elif self.recurrence == "yearly":
            self.interval_months = 12

        elif self.recurrence == "monthly":
            self.interval_months = 1

        if self.recurrence == "custom":
            if self.interval_months <= 0:
                raise ValueError(
                    "Custom interval must be greater than zero."
                )


@dataclass
class BillOccurrence:
    """Represents one scheduled payment of a bill."""

    id: int
    source_bill_id: int
    name: str
    amount: Decimal
    due_date: date
    status: str = "unpaid"

    def to_bill(self) -> Bill:
        """Convert this occurrence into a Bill for the allocation engine."""

        return Bill(
            id=self.id,
            name=self.name,
            amount=self.amount,
            due_date=self.due_date,
            status=self.status,
            definition_id=self.source_bill_id
        )


def days_in_month(year: int, month: int) -> int:
    """Return the number of days in a month."""

    import calendar

    return calendar.monthrange(year, month)[1]


def add_months(original_date: date, months: int) -> date:
    """
    Add calendar months while keeping the original day when possible.

    Example:
    January 31 -> February 28 -> March 31.
    """

    month_index = original_date.month - 1 + months

    year = original_date.year + month_index // 12
    month = month_index % 12 + 1

    day = min(
        original_date.day,
        days_in_month(year, month)
    )

    return date(year, month, day)


def generate_bill_occurrences(
    bills: list[BillDefinition],
    forecast_start: date,
    forecast_days: int = 365
) -> list[BillOccurrence]:
    """
    Generate bill occurrences within a forecast period.

    The forecast includes forecast_start and excludes
    forecast_start + forecast_days.

    Paid occurrences are included with status='paid'.
    The allocation engine will skip paid bills.
    """

    if forecast_days <= 0:
        raise ValueError("Forecast days must be greater than zero.")

    bill_ids = [bill.id for bill in bills]

    if len(bill_ids) != len(set(bill_ids)):
        raise ValueError("Bill IDs must be unique.")

    forecast_end = date.fromordinal(
        forecast_start.toordinal() + forecast_days
    )

    occurrences = []
    next_occurrence_id = 1

    for bill in bills:

        current_date = bill.first_due_date
        occurrence_number = 0

        if bill.recurrence != "once":

            if current_date < forecast_start:

                months_per_interval = bill.interval_months

                month_difference = (
                    (forecast_start.year - current_date.year) * 12
                    + forecast_start.month - current_date.month
                )

                occurrence_number = max(
                    0,
                    month_difference // months_per_interval
                )

                current_date = add_months(
                    bill.first_due_date,
                    occurrence_number * months_per_interval
                )

                while current_date < forecast_start:

                    occurrence_number += 1

                    current_date = add_months(
                        bill.first_due_date,
                        occurrence_number * months_per_interval
                    )

        while current_date < forecast_end:

            if current_date >= forecast_start:

                status = (
                    "paid"
                    if current_date in bill.paid_dates
                    else "unpaid"
                )

                occurrences.append(
                    BillOccurrence(
                        id=next_occurrence_id,
                        source_bill_id=bill.id,
                        name=bill.name,
                        amount=bill.amount,
                        due_date=current_date,
                        status=status
                    )
                )

                next_occurrence_id += 1

            if bill.recurrence == "once":
                break

            occurrence_number += 1

            current_date = add_months(
                bill.first_due_date,
                occurrence_number * bill.interval_months
            )

    return sorted(
        occurrences,
        key=lambda occurrence: (
            occurrence.due_date,
            occurrence.id
        )
    )


def mark_bill_paid(
    bill: BillDefinition,
    payment_date: date
) -> None:
    """Mark a scheduled bill occurrence as paid."""

    bill.paid_dates.add(payment_date)


def mark_bill_unpaid(
    bill: BillDefinition,
    payment_date: date
) -> None:
    """Mark a previously paid bill occurrence as unpaid."""

    bill.paid_dates.discard(payment_date)
