
from datetime import date
from decimal import Decimal

import pytest

from database.db import Database
from database.repository import Repository


@pytest.fixture
def repository(tmp_path):
    database = Database(tmp_path / "test.db")

    return Repository(database)


@pytest.fixture
def bill_id(repository):
    return repository.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1),
        "monthly"
    )


def test_save_allocation_override(repository, bill_id):
    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "600"
    )

    overrides = repository.load_allocation_overrides()

    assert len(overrides) == 1
    assert overrides[0]["bill_id"] == bill_id
    assert overrides[0]["amount"] == Decimal("600.00")


def test_update_existing_override(repository, bill_id):
    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "600"
    )

    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "800"
    )

    overrides = repository.load_allocation_overrides()

    assert len(overrides) == 1
    assert overrides[0]["amount"] == Decimal("800.00")


def test_filter_overrides_by_bill(repository, bill_id):
    second_bill = repository.add_bill(
        "Electricity",
        "150",
        date(2027, 1, 10)
    )

    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "600"
    )

    repository.save_allocation_override(
        second_bill,
        date(2027, 1, 10),
        "paycheck",
        "paycheck:2027-01-01",
        "150"
    )

    overrides = repository.load_allocation_overrides(
        bill_id=bill_id
    )

    assert len(overrides) == 1
    assert overrides[0]["bill_id"] == bill_id


def test_filter_overrides_by_due_date(repository, bill_id):
    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "600"
    )

    repository.save_allocation_override(
        bill_id,
        date(2027, 2, 1),
        "paycheck",
        "paycheck:2027-01-15",
        "600"
    )

    overrides = repository.load_allocation_overrides(
        bill_due_date=date(2027, 2, 1)
    )

    assert len(overrides) == 1
    assert overrides[0]["bill_due_date"] == date(2027, 2, 1)


def test_delete_one_override(repository, bill_id):
    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "600"
    )

    deleted = repository.delete_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01"
    )

    assert deleted is True
    assert repository.load_allocation_overrides() == []


def test_clear_all_overrides_for_bill(repository, bill_id):
    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-01",
        "600"
    )

    repository.save_allocation_override(
        bill_id,
        date(2027, 1, 1),
        "paycheck",
        "paycheck:2027-01-15",
        "600"
    )

    deleted = repository.clear_bill_allocation_overrides(
        bill_id,
        date(2027, 1, 1)
    )

    assert deleted == 2
    assert repository.load_allocation_overrides() == []


def test_reject_invalid_allocation_amount(repository, bill_id):
    with pytest.raises(ValueError):
        repository.save_allocation_override(
            bill_id,
            date(2027, 1, 1),
            "paycheck",
            "paycheck:2027-01-01",
            "-100"
        )


def test_reject_invalid_income_type(repository, bill_id):
    with pytest.raises(ValueError):
        repository.save_allocation_override(
            bill_id,
            date(2027, 1, 1),
            "invalid",
            "unknown",
            "100"
        )
