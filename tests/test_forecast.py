
from datetime import date
from decimal import Decimal

from core.allocation_engine import IncomeEvent
from core.bill_manager import BillDefinition
from core.paycheck_scheduler import PaySchedule
from core.forecast_engine import build_forecast


def test_forecast_generates_regular_paychecks():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[],
        bill_definitions=[],
        forecast_start=date(2027, 1, 1),
        forecast_days=45
    )

    assert len(forecast.incomes) == 4
    assert forecast.total_expected_income == Decimal("4000.00")


def test_forecast_includes_additional_income():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    bonus = IncomeEvent(
        id=1,
        description="Work Bonus",
        amount=Decimal("500"),
        income_date=date(2027, 1, 10),
        income_type="bonus",
        status="confirmed"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[bonus],
        bill_definitions=[],
        forecast_start=date(2027, 1, 1),
        forecast_days=31
    )

    assert forecast.total_confirmed_income == Decimal("500.00")
    assert forecast.total_expected_income == Decimal("3000.00")
    assert forecast.total_income == Decimal("3500.00")


def test_forecast_allocates_money_to_bills():

    schedule = PaySchedule(
        amount=1500,
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("1200"),
        first_due_date=date(2027, 1, 20),
        recurrence="monthly"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[],
        bill_definitions=[rent],
        forecast_start=date(2027, 1, 1),
        forecast_days=31
    )

    assert forecast.total_reserved == Decimal("1200.00")
    assert forecast.total_shortfall == Decimal("0.00")
    assert forecast.total_unallocated == Decimal("3300.00")


def test_forecast_identifies_underfunded_bills():

    schedule = PaySchedule(
        amount=500,
        start_date=date(2027, 1, 1),
        frequency="weekly"
    )

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("2000"),
        first_due_date=date(2027, 1, 5),
        recurrence="monthly"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[],
        bill_definitions=[rent],
        forecast_start=date(2027, 1, 1),
        forecast_days=30
    )

    assert len(forecast.underfunded_bills) == 1
    assert forecast.total_shortfall == Decimal("1500.00")


def test_forecast_can_exclude_expected_income():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("1200"),
        first_due_date=date(2027, 1, 20),
        recurrence="monthly"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[],
        bill_definitions=[rent],
        forecast_start=date(2027, 1, 1),
        forecast_days=31,
        include_expected=False
    )

    assert forecast.total_expected_income == Decimal("3000.00")
    assert forecast.total_income == Decimal("0.00")
    assert forecast.total_reserved == Decimal("0.00")
    assert forecast.total_shortfall == Decimal("1200.00")


def test_forecast_creates_timeline():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="weekly"
    )

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("500"),
        first_due_date=date(2027, 1, 10),
        recurrence="monthly"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[],
        bill_definitions=[rent],
        forecast_start=date(2027, 1, 1),
        forecast_days=31
    )

    event_types = {
        event.event_type for event in forecast.timeline
    }

    assert "income" in event_types
    assert "bill_due" in event_types
    assert "reservation" in event_types

    assert forecast.timeline == sorted(
        forecast.timeline,
        key=lambda event: (
            event.event_date,
            {
                "income": 0,
                "reservation": 1,
                "bill_due": 2
            }.get(event.event_type, 99),
            event.reference_id or 0
        )
    )


def test_forecast_excludes_events_outside_date_range():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="weekly"
    )

    bonus = IncomeEvent(
        id=1,
        description="Future Bonus",
        amount=Decimal("500"),
        income_date=date(2027, 2, 15),
        income_type="bonus",
        status="confirmed"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[bonus],
        bill_definitions=[],
        forecast_start=date(2027, 1, 1),
        forecast_days=31
    )

    assert all(
        income.income_date < date(2027, 2, 1)
        for income in forecast.incomes
    )

    assert forecast.total_confirmed_income == Decimal("0.00")


def test_forecast_does_not_assume_starting_balance():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="weekly"
    )

    forecast = build_forecast(
        pay_schedule=schedule,
        additional_incomes=[],
        bill_definitions=[],
        forecast_start=date(2027, 1, 1),
        forecast_days=30
    )

    assert not hasattr(forecast, "starting_balance")
    assert forecast.total_expected_income > Decimal("0.00")
