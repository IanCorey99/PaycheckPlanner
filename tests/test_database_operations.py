
from datetime import date
from decimal import Decimal

import pytest

from database.db import Database, to_cents, from_cents


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "test.db")


def test_money_conversion():
    assert to_cents("125.75") == 12575
    assert from_cents(12575) == Decimal("125.75")


def test_rejects_negative_money():
    with pytest.raises(ValueError):
        to_cents("-10.00")


def test_save_and_load_pay_schedule(db):
    db.save_pay_schedule(
        amount="1500.00",
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    schedule = db.get_pay_schedule()

    assert schedule["amount"] == Decimal("1500.00")
    assert schedule["start_date"] == date(2027, 1, 1)
    assert schedule["frequency"] == "biweekly"


def test_update_pay_schedule(db):
    db.save_pay_schedule(
        "1500",
        date(2027, 1, 1),
        "biweekly"
    )

    db.save_pay_schedule(
        "1800",
        date(2027, 1, 5),
        "weekly"
    )

    schedule = db.get_pay_schedule()

    assert schedule["amount"] == Decimal("1800.00")
    assert schedule["frequency"] == "weekly"


def test_add_and_get_income(db):
    income_id = db.add_income(
        "Work Bonus",
        "500.00",
        date(2027, 1, 15),
        "bonus",
        "expected"
    )

    income = db.get_income()

    assert income[0]["id"] == income_id
    assert income[0]["description"] == "Work Bonus"
    assert income[0]["amount"] == Decimal("500.00")
    assert income[0]["status"] == "expected"


def test_update_income(db):
    income_id = db.add_income(
        "Bonus",
        "500",
        date(2027, 1, 15)
    )

    updated = db.update_income(
        income_id,
        "Confirmed Bonus",
        "750",
        date(2027, 1, 20),
        "bonus",
        "confirmed"
    )

    assert updated is True

    income = db.get_income()[0]

    assert income["description"] == "Confirmed Bonus"
    assert income["amount"] == Decimal("750.00")
    assert income["status"] == "confirmed"


def test_delete_income(db):
    income_id = db.add_income(
        "Bonus",
        "500",
        date(2027, 1, 15)
    )

    assert db.delete_income(income_id) is True
    assert db.get_income() == []


def test_add_and_get_bill(db):
    bill_id = db.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1),
        "monthly"
    )

    bill = db.get_bills()[0]

    assert bill["id"] == bill_id
    assert bill["name"] == "Rent"
    assert bill["amount"] == Decimal("1200.00")
    assert bill["recurrence"] == "monthly"


def test_update_bill(db):
    bill_id = db.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1)
    )

    updated = db.update_bill(
        bill_id,
        "New Rent",
        "1300",
        date(2027, 2, 1),
        "monthly"
    )

    assert updated is True

    bill = db.get_bills()[0]

    assert bill["name"] == "New Rent"
    assert bill["amount"] == Decimal("1300.00")


def test_delete_bill(db):
    bill_id = db.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1)
    )

    assert db.delete_bill(bill_id) is True
    assert db.get_bills() == []


def test_mark_bill_paid(db):
    bill_id = db.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1)
    )

    assert db.mark_bill_paid(
        bill_id,
        date(2027, 1, 1)
    ) is True

    assert db.get_paid_dates(bill_id) == [
        date(2027, 1, 1)
    ]


def test_mark_bill_unpaid(db):
    bill_id = db.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1)
    )

    db.mark_bill_paid(bill_id, date(2027, 1, 1))

    assert db.mark_bill_unpaid(
        bill_id,
        date(2027, 1, 1)
    ) is True

    assert db.get_paid_dates(bill_id) == []


def test_settings(db):
    db.save_setting("forecast_days", 365)

    assert db.get_setting("forecast_days") == "365"
    assert db.get_setting("missing_setting", "default") == "default"


def test_rejects_invalid_income_status(db):
    with pytest.raises(ValueError):
        db.add_income(
            "Bonus",
            "100",
            date(2027, 1, 15),
            status="invalid"
        )
