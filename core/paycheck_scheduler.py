
"""
Paycheck Planner - Paycheck Scheduler

Generates upcoming paycheck dates based on the user's
selected pay frequency.

Supported schedules:
- Weekly
- Biweekly
- Twice monthly
- Monthly
- Custom interval
"""

from dataclasses import dataclass
from datetime import date, timedelta
import calendar


@dataclass
class PaySchedule:
    amount: float
    start_date: date
    frequency: str
    second_pay_day: int | None = None
    custom_interval: int | None = None

    def __post_init__(self):
        if self.amount <= 0:
            raise ValueError("Paycheck amount must be greater than zero.")

        valid_frequencies = (
            "weekly",
            "biweekly",
            "twice_monthly",
            "monthly",
            "custom"
        )

        if self.frequency not in valid_frequencies:
            raise ValueError("Invalid paycheck frequency.")

        if self.frequency == "twice_monthly":
            if self.second_pay_day is None:
                raise ValueError(
                    "A second payday is required for twice-monthly pay."
                )

            if not 1 <= self.start_date.day <= 31:
                raise ValueError("Invalid first payday.")

            if not 1 <= self.second_pay_day <= 31:
                raise ValueError("Second payday must be between 1 and 31.")

            if self.second_pay_day <= self.start_date.day:
                raise ValueError(
                    "Second payday must be after the first payday."
                )

        if self.frequency == "custom":
            if self.custom_interval is None or self.custom_interval <= 0:
                raise ValueError(
                    "Custom interval must be a positive number of days."
                )


def days_in_month(year: int, month: int) -> int:
    """Return the number of days in a month."""
    return calendar.monthrange(year, month)[1]


def safe_month_date(year: int, month: int, day: int) -> date:
    """
    Create a date while adjusting dates that don't exist.

    Example:
    February 31 becomes February 28 (or February 29 in a leap year).
    """
    last_day = days_in_month(year, month)
    adjusted_day = min(day, last_day)

    return date(year, month, adjusted_day)


def add_months(original_date: date, months: int) -> date:
    """Add calendar months while keeping the original day when possible."""
    month_index = original_date.month - 1 + months

    year = original_date.year + month_index // 12
    month = month_index % 12 + 1

    return safe_month_date(
        year,
        month,
        original_date.day
    )


def generate_paydays(
    schedule: PaySchedule,
    forecast_start: date,
    forecast_days: int = 365
) -> list[date]:
    """
    Generate all paycheck dates inside the forecast period.

    The forecast includes forecast_start and excludes the date
    forecast_start + forecast_days.

    For twice-monthly schedules, the first payday is the
    schedule's start_date day of the month and the second payday
    is second_pay_day.
    """

    if forecast_days <= 0:
        raise ValueError("Forecast days must be greater than zero.")

    forecast_end = forecast_start + timedelta(days=forecast_days)

    paydays = []

    if schedule.frequency == "weekly":
        interval = 7

    elif schedule.frequency == "biweekly":
        interval = 14

    elif schedule.frequency == "custom":
        interval = schedule.custom_interval

    else:
        interval = None

    # Weekly, biweekly, and custom schedules.
    if interval is not None:

        current_date = schedule.start_date

        # Move forward until reaching the forecast period.
        if current_date < forecast_start:
            days_difference = (forecast_start - current_date).days

            intervals_to_skip = (
                days_difference + interval - 1
            ) // interval

            current_date += timedelta(
                days=intervals_to_skip * interval
            )

        while current_date < forecast_end:

            if current_date >= forecast_start:
                paydays.append(current_date)

            current_date += timedelta(days=interval)

        return paydays

    # Twice-monthly schedule.
    if schedule.frequency == "twice_monthly":

        first_day = schedule.start_date.day
        second_day = schedule.second_pay_day

        current_month = date(
            forecast_start.year,
            forecast_start.month,
            1
        )

        while current_month < forecast_end:

            first_payday = safe_month_date(
                current_month.year,
                current_month.month,
                first_day
            )

            second_payday = safe_month_date(
                current_month.year,
                current_month.month,
                second_day
            )

            for payday in (first_payday, second_payday):

                if forecast_start <= payday < forecast_end:
                    paydays.append(payday)

            current_month = add_months(current_month, 1)

        return sorted(paydays)

    # Monthly schedule.
    if schedule.frequency == "monthly":

        current_date = date(
            forecast_start.year,
            forecast_start.month,
            1
        )

        while current_date < forecast_end:

            payday = safe_month_date(
                current_date.year,
                current_date.month,
                schedule.start_date.day
            )

            if forecast_start <= payday < forecast_end:
                paydays.append(payday)

            current_date = add_months(current_date, 1)

        return paydays

    return []
