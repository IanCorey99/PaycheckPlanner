
from datetime import date

from core.paycheck_scheduler import (
    PaySchedule,
    generate_paydays
)


def test_weekly_schedule():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="weekly"
    )

    paydays = generate_paydays(
        schedule,
        date(2027, 1, 1),
        28
    )

    assert paydays == [
        date(2027, 1, 1),
        date(2027, 1, 8),
        date(2027, 1, 15),
        date(2027, 1, 22)
    ]


def test_biweekly_schedule():

    schedule = PaySchedule(
        amount=1500,
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    paydays = generate_paydays(
        schedule,
        date(2027, 1, 1),
        42
    )

    assert paydays == [
        date(2027, 1, 1),
        date(2027, 1, 15),
        date(2027, 1, 29)
    ]


def test_twice_monthly_schedule():

    schedule = PaySchedule(
        amount=1500,
        start_date=date(2027, 1, 1),
        frequency="twice_monthly",
        second_pay_day=15
    )

    paydays = generate_paydays(
        schedule,
        date(2027, 1, 1),
        59
    )

    assert paydays == [
        date(2027, 1, 1),
        date(2027, 1, 15),
        date(2027, 2, 1),
        date(2027, 2, 15)
    ]


def test_monthly_schedule():

    schedule = PaySchedule(
        amount=2000,
        start_date=date(2027, 1, 31),
        frequency="monthly"
    )

    paydays = generate_paydays(
        schedule,
        date(2027, 1, 1),
        90
    )

    assert paydays == [
        date(2027, 1, 31),
        date(2027, 2, 28),
        date(2027, 3, 31)
    ]


def test_custom_schedule():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="custom",
        custom_interval=10
    )

    paydays = generate_paydays(
        schedule,
        date(2027, 1, 1),
        35
    )

    assert paydays == [
        date(2027, 1, 1),
        date(2027, 1, 11),
        date(2027, 1, 21),
        date(2027, 1, 31)
    ]


def test_forecast_skips_earlier_paydays():

    schedule = PaySchedule(
        amount=1000,
        start_date=date(2027, 1, 1),
        frequency="weekly"
    )

    paydays = generate_paydays(
        schedule,
        date(2027, 1, 15),
        21
    )

    assert paydays == [
        date(2027, 1, 15),
        date(2027, 1, 22),
        date(2027, 1, 29)
    ]
