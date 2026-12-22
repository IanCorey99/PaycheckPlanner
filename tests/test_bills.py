
from datetime import date
from decimal import Decimal

from core.bill_manager import (
    BillDefinition,
    generate_bill_occurrences,
    mark_bill_paid,
    mark_bill_unpaid
)


def test_monthly_bill_generates_occurrences():

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("1200"),
        first_due_date=date(2027, 1, 1),
        recurrence="monthly"
    )

    occurrences = generate_bill_occurrences(
        [rent],
        date(2027, 1, 1),
        90
    )

    assert [item.due_date for item in occurrences] == [
        date(2027, 1, 1),
        date(2027, 2, 1),
        date(2027, 3, 1)
    ]


def test_one_time_expense_only_appears_once():

    expense = BillDefinition(
        id=1,
        name="Car Repair",
        amount=Decimal("500"),
        first_due_date=date(2027, 1, 10),
        recurrence="once"
    )

    occurrences = generate_bill_occurrences(
        [expense],
        date(2027, 1, 1),
        365
    )

    assert len(occurrences) == 1
    assert occurrences[0].name == "Car Repair"


def test_quarterly_bill():

    insurance = BillDefinition(
        id=1,
        name="Insurance",
        amount=Decimal("300"),
        first_due_date=date(2027, 1, 15),
        recurrence="quarterly"
    )

    occurrences = generate_bill_occurrences(
        [insurance],
        date(2027, 1, 1),
        365
    )

    assert [item.due_date for item in occurrences] == [
        date(2027, 1, 15),
        date(2027, 4, 15),
        date(2027, 7, 15),
        date(2027, 10, 15)
    ]


def test_monthly_bill_handles_short_months():

    bill = BillDefinition(
        id=1,
        name="Payment",
        amount=Decimal("100"),
        first_due_date=date(2027, 1, 31),
        recurrence="monthly"
    )

    occurrences = generate_bill_occurrences(
        [bill],
        date(2027, 1, 1),
        90
    )

    assert [item.due_date for item in occurrences] == [
        date(2027, 1, 31),
        date(2027, 2, 28),
        date(2027, 3, 31)
    ]


def test_paid_bill_is_marked_paid():

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("1200"),
        first_due_date=date(2027, 1, 1),
        recurrence="monthly"
    )

    mark_bill_paid(rent, date(2027, 1, 1))

    occurrences = generate_bill_occurrences(
        [rent],
        date(2027, 1, 1),
        60
    )

    assert occurrences[0].status == "paid"
    assert occurrences[1].status == "unpaid"


def test_bill_can_be_marked_unpaid_again():

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("1200"),
        first_due_date=date(2027, 1, 1),
        recurrence="monthly"
    )

    mark_bill_paid(rent, date(2027, 1, 1))
    mark_bill_unpaid(rent, date(2027, 1, 1))

    occurrences = generate_bill_occurrences(
        [rent],
        date(2027, 1, 1),
        60
    )

    assert occurrences[0].status == "unpaid"


def test_custom_recurrence():

    bill = BillDefinition(
        id=1,
        name="Membership",
        amount=Decimal("50"),
        first_due_date=date(2027, 1, 1),
        recurrence="custom",
        interval_months=6
    )

    occurrences = generate_bill_occurrences(
        [bill],
        date(2027, 1, 1),
        365
    )

    assert [item.due_date for item in occurrences] == [
        date(2027, 1, 1),
        date(2027, 7, 1)
    ]


def test_occurrences_can_be_converted_for_allocation():

    rent = BillDefinition(
        id=1,
        name="Rent",
        amount=Decimal("1200"),
        first_due_date=date(2027, 1, 1),
        recurrence="monthly"
    )

    occurrences = generate_bill_occurrences(
        [rent],
        date(2027, 1, 1),
        60
    )

    bill = occurrences[0].to_bill()

    assert bill.name == "Rent"
    assert bill.amount == Decimal("1200.00")
    assert bill.status == "unpaid"
