"""
conftest.py

Shared set-up for the API tests. pytest loads this file automatically.

The API tests use a REAL PostgreSQL database, not a fake one. That way they
also prove that our SQL and our database rules work.

To keep your normal data safe, the tests never touch the main database.
They create and use a separate database called "wiremit_test", and rebuild
its tables from schema.sql and seed.sql before every test. Each test
therefore starts from exactly the same known data.

The database must be running first (see the README).
"""

import os
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.config import database_settings

TEST_DATABASE = "wiremit_test"
DB_FOLDER = Path(__file__).parent.parent / "db"


@pytest.fixture(scope="session")
def test_database():
    """
    Runs once for the whole test run: make sure the test database exists,
    then point the service at it.
    """
    try:
        # CREATE DATABASE cannot run inside a transaction, so we use
        # autocommit (each statement is saved immediately).
        with psycopg.connect(**database_settings(), autocommit=True) as connection:
            exists = connection.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DATABASE,)
            ).fetchone()
            if not exists:
                connection.execute(f"CREATE DATABASE {TEST_DATABASE}")
    except psycopg.OperationalError as error:
        message = f"The database is not running, so the API tests cannot run: {error}"
        # In the CI pipeline a missing database is a real failure. On a
        # laptop we skip with a clear message instead (the fee tests still run).
        if os.environ.get("CI"):
            pytest.fail(message)
        pytest.skip(message)

    # From here on, the service connects to the test database.
    os.environ["DB_NAME"] = TEST_DATABASE


@pytest.fixture
def client(test_database):
    """
    Runs before every API test: rebuild the tables and sample data, then
    hand the test a client that can call the API.

    TestClient calls the API directly in memory, so no server has to be
    started, but the requests go through exactly the same code.
    """
    with psycopg.connect(**database_settings()) as connection:
        connection.execute("DROP TABLE IF EXISTS transfers, recipients, customers")
        connection.execute((DB_FOLDER / "schema.sql").read_text())
        connection.execute((DB_FOLDER / "seed.sql").read_text())

    from app.main import app

    return TestClient(app)
