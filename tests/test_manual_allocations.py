
from datetime import date
from decimal import Decimal

import pytest

from core.allocation_engine import (
    IncomeEvent,
    Bill,
    allocate_bills
)


def test_manual_allocation_overrides_automatic():
    incomes = [
        IncomeEvent(
            1, "Paycheck 1", 1500,
            date(2027, 1, 1)
        ),
        IncomeEvent(
            2, "Paycheck 2", 1500,
            date(2027, 1, 15)
        )
    ]

    bills = [
        Bill(
            10, "Rent", 1200,
            date(2027, 1, 20),
            definition_id=5
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 20),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("800")
        },
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 20),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-15",
            "amount": Decimal("400")
        }
    ]

    result = allocate_bills(
        incomes,
        bills,
        allocation_overrides=overrides
    )

    rent = result.bills[0]

    assert rent.allocated == Decimal("1200.00")
    assert rent.shortfall == Decimal("0.00")
    assert len(rent.allocations) == 2


def test_manual_allocation_can_leave_shortfall():
    incomes = [
        IncomeEvent(
            1, "Paycheck", 1500,
            date(2027, 1, 1)
        )
    ]

    bills = [
        Bill(
            10, "Rent", 1200,
            date(2027, 1, 20),
            definition_id=5
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 20),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("700")
        }
    ]

    result = allocate_bills(
        incomes,
        bills,
        allocation_overrides=overrides
    )

    assert result.bills[0].allocated == Decimal("700.00")
    assert result.bills[0].shortfall == Decimal("500.00")


def test_manual_allocation_cannot_exceed_paycheck():
    incomes = [
        IncomeEvent(
            1, "Paycheck", 500,
            date(2027, 1, 1)
        )
    ]

    bills = [
        Bill(
            10, "Rent", 1200,
            date(2027, 1, 20),
            definition_id=5
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 20),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("600")
        }
    ]

    with pytest.raises(ValueError):
        allocate_bills(
            incomes,
            bills,
            allocation_overrides=overrides
        )


def test_manual_allocation_cannot_exceed_bill():
    incomes = [
        IncomeEvent(
            1, "Paycheck", 1500,
            date(2027, 1, 1)
        )
    ]

    bills = [
        Bill(
            10, "Rent", 1200,
            date(2027, 1, 20),
            definition_id=5
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 20),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("1300")
        }
    ]

    with pytest.raises(ValueError):
        allocate_bills(
            incomes,
            bills,
            allocation_overrides=overrides
        )


def test_manual_allocation_cannot_use_future_income():
    incomes = [
        IncomeEvent(
            1, "Paycheck", 1500,
            date(2027, 1, 15)
        )
    ]

    bills = [
        Bill(
            10, "Rent", 1200,
            date(2027, 1, 10),
            definition_id=5
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 10),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-15",
            "amount": Decimal("500")
        }
    ]

    with pytest.raises(ValueError):
        allocate_bills(
            incomes,
            bills,
            allocation_overrides=overrides
        )


def test_manual_allocations_cannot_reuse_income():
    incomes = [
        IncomeEvent(
            1, "Paycheck", 1000,
            date(2027, 1, 1)
        )
    ]

    bills = [
        Bill(
            10, "Rent", 700,
            date(2027, 1, 10),
            definition_id=5
        ),
        Bill(
            11, "Electricity", 500,
            date(2027, 1, 15),
            definition_id=6
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 10),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("700")
        },
        {
            "bill_id": 6,
            "bill_due_date": date(2027, 1, 15),
            "income_type": "paycheck",
            "income_reference": "paycheck:2027-01-01",
            "amount": Decimal("500")
        }
    ]

    with pytest.raises(ValueError):
        allocate_bills(
            incomes,
            bills,
            allocation_overrides=overrides
        )


def test_manual_additional_income_allocation():
    incomes = [
        IncomeEvent(
            1,
            "Work Bonus",
            500,
            date(2027, 1, 10),
            income_type="bonus",
            status="confirmed"
        )
    ]

    bills = [
        Bill(
            10, "Electricity", 300,
            date(2027, 1, 15),
            definition_id=5
        )
    ]

    overrides = [
        {
            "bill_id": 5,
            "bill_due_date": date(2027, 1, 15),
            "income_type": "additional",
            "income_reference": "additional:1",
            "amount": Decimal("300")
        }
    ]

    result = allocate_bills(
        incomes,
        bills,
        allocation_overrides=overrides
    )

    assert result.bills[0].allocated == Decimal("300.00")
    assert result.total_unallocated == Decimal("200.00")
