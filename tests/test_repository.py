
from datetime import date
from decimal import Decimal

from database.db import Database
from database.repository import Repository

from core.paycheck_scheduler import PaySchedule
from core.allocation_engine import IncomeEvent
from core.bill_manager import BillDefinition


def test_repository_saves_and_loads_pay_schedule(tmp_path):
    database = Database(tmp_path / "test.db")
    repository = Repository(database)

    schedule = PaySchedule(
        amount=1500,
        start_date=date(2027, 1, 1),
        frequency="biweekly"
    )

    repository.save_pay_schedule(schedule)

    loaded = repository.load_pay_schedule()

    assert isinstance(loaded, PaySchedule)
    assert loaded.amount == Decimal("1500")
    assert loaded.start_date == date(2027, 1, 1)
    assert loaded.frequency == "biweekly"


def test_repository_loads_additional_income(tmp_path):
    database = Database(tmp_path / "test.db")
    repository = Repository(database)

    repository.add_additional_income(
        description="Work Bonus",
        amount="500",
        income_date=date(2027, 1, 15),
        income_type="bonus",
        status="confirmed"
    )

    incomes = repository.load_additional_income()

    assert len(incomes) == 1
    assert isinstance(incomes[0], IncomeEvent)
    assert incomes[0].description == "Work Bonus"
    assert incomes[0].amount == Decimal("500")
    assert incomes[0].status == "confirmed"


def test_repository_loads_bills(tmp_path):
    database = Database(tmp_path / "test.db")
    repository = Repository(database)

    repository.add_bill(
        name="Rent",
        amount="1200",
        first_due_date=date(2027, 1, 1),
        recurrence="monthly"
    )

    bills = repository.load_bills()

    assert len(bills) == 1
    assert isinstance(bills[0], BillDefinition)
    assert bills[0].name == "Rent"
    assert bills[0].amount == Decimal("1200")


def test_repository_restores_paid_dates(tmp_path):
    database = Database(tmp_path / "test.db")
    repository = Repository(database)

    bill_id = repository.add_bill(
        name="Electricity",
        amount="150",
        first_due_date=date(2027, 1, 10),
        recurrence="monthly"
    )

    repository.mark_bill_paid(
        bill_id,
        date(2027, 1, 10)
    )

    bills = repository.load_bills()

    assert date(2027, 1, 10) in bills[0].paid_dates


def test_repository_loads_all_forecast_inputs(tmp_path):
    database = Database(tmp_path / "test.db")
    repository = Repository(database)

    repository.save_pay_schedule(
        PaySchedule(
            amount=1500,
            start_date=date(2027, 1, 1),
            frequency="biweekly"
        )
    )

    repository.add_additional_income(
        "Bonus",
        "300",
        date(2027, 1, 20)
    )

    repository.add_bill(
        "Rent",
        "1200",
        date(2027, 1, 1)
    )

    result = repository.load_forecast_inputs()

    assert isinstance(result["pay_schedule"], PaySchedule)
    assert len(result["additional_incomes"]) == 1
    assert len(result["bill_definitions"]) == 1


def test_repository_returns_empty_data_when_nothing_saved(tmp_path):
    database = Database(tmp_path / "test.db")
    repository = Repository(database)

    result = repository.load_forecast_inputs()

    assert result["pay_schedule"] is None
    assert result["additional_incomes"] == []
    assert result["bill_definitions"] == []
