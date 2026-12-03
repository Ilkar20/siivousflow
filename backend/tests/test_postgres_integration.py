"""Run against disposable Postgres test DB only, not the demo database."""
import os

import pytest
from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.orm import Session

from app.models import Absence, Employee, Shift, Site


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Set TEST_DATABASE_URL to run PostgreSQL integration tests",
)
def test_migrated_postgres_schema():
    engine = create_engine(os.environ["TEST_DATABASE_URL"])
    try:
        tables = set(inspect(engine).get_table_names())
        assert {"employees", "sites", "shifts", "absences", "alembic_version"} <= tables
        with Session(engine) as db:
            for model in (Employee, Site, Shift, Absence):
                assert db.scalar(select(func.count()).select_from(model)) >= 0
    finally:
        engine.dispose()
