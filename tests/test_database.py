
from database.models import create_database


def test_database_creates_successfully(tmp_path):
    database_path = tmp_path / "test_database.db"

    result = create_database(database_path)

    assert result.exists()


def test_database_creates_required_tables(tmp_path):
    database_path = tmp_path / "test_database.db"

    create_database(database_path)

    import sqlite3

    connection = sqlite3.connect(database_path)

    cursor = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )

    tables = {
        row[0] for row in cursor.fetchall()
    }

    connection.close()

    assert "pay_schedule" in tables
    assert "additional_income" in tables
    assert "bills" in tables
    assert "bill_paid_dates" in tables
    assert "allocation_overrides" in tables
    assert "app_settings" in tables
