
from datetime import date
from decimal import Decimal

from core.allocation_engine import (
    IncomeEvent,
    Bill,
    allocate_bills
)


def test_large_bill_splits_across_paychecks():

    incomes = [
        IncomeEvent(
            1, "Paycheck 1", Decimal("1000"),
            date(2027, 1, 2)
        ),
        IncomeEvent(
            2, "Paycheck 2", Decimal("1000"),
            date(2027, 1, 16)
        )
    ]

    bills = [
        Bill(
            1, "Rent", Decimal("1200"),
            date(2027, 1, 20)
        )
    ]

    plan = allocate_bills(incomes, bills)

    rent = plan.bills[0]

    assert rent.allocated == Decimal("1200.00")
    assert rent.shortfall == Decimal("0.00")
    assert len(rent.allocations) == 2


def test_income_cannot_be_allocated_twice():

    incomes = [
        IncomeEvent(
            1, "Paycheck", Decimal("1000"),
            date(2027, 1, 2)
        )
    ]

    bills = [
        Bill(
            1, "Rent", Decimal("800"),
            date(2027, 1, 10)
        ),
        Bill(
            2, "Electricity", Decimal("400"),
            date(2027, 1, 15)
        )
    ]

    plan = allocate_bills(incomes, bills)

    assert plan.bills[0].allocated == Decimal("800.00")
    assert plan.bills[1].allocated == Decimal("200.00")
    assert plan.bills[1].shortfall == Decimal("200.00")


def test_additional_income_is_included():

    incomes = [
        IncomeEvent(
            1, "Paycheck", Decimal("1000"),
            date(2027, 1, 2)
        ),
        IncomeEvent(
            2, "Bonus", Decimal("500"),
            date(2027, 1, 8),
            income_type="bonus"
        )
    ]

    bills = [
        Bill(
            1, "Rent", Decimal("1400"),
            date(2027, 1, 15)
        )
    ]

    plan = allocate_bills(incomes, bills)

    assert plan.total_income == Decimal("1500.00")
    assert plan.total_reserved == Decimal("1400.00")
    assert plan.total_unallocated == Decimal("100.00")


def test_future_income_cannot_pay_earlier_bill():

    incomes = [
        IncomeEvent(
            1, "Future paycheck", Decimal("1000"),
            date(2027, 1, 20)
        )
    ]

    bills = [
        Bill(
            1, "Rent", Decimal("800"),
            date(2027, 1, 10)
        )
    ]

    plan = allocate_bills(incomes, bills)

    assert plan.bills[0].allocated == Decimal("0.00")
    assert plan.bills[0].shortfall == Decimal("800.00")


def test_expected_income_can_be_excluded():

    incomes = [
        IncomeEvent(
            1, "Expected bonus", Decimal("500"),
            date(2027, 1, 5),
            income_type="bonus",
            status="expected"
        )
    ]

    bills = [
        Bill(
            1, "Rent", Decimal("400"),
            date(2027, 1, 10)
        )
    ]

    plan = allocate_bills(
        incomes,
        bills,
        include_expected=False
    )

    assert plan.total_income == Decimal("0.00")
    assert plan.bills[0].shortfall == Decimal("400.00")
