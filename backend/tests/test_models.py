from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models.entities import Absence, Base, Employee, Shift, Site


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def times():
    start = datetime(2027, 1, 15, 8, tzinfo=timezone.utc)
    return start, start + timedelta(hours=4)


def test_employee_and_site_persist(session):
    session.add_all([Employee(name="Test Worker"), Site(name="Test Site", address="Demo Street 1")])
    session.commit()
    assert session.scalar(select(Employee.name)) == "Test Worker"
    assert session.scalar(select(Site.address)) == "Demo Street 1"


def test_shift_with_relationships(session):
    employee, site = Employee(name="Demo"), Site(name="Site", address="Fake Road")
    session.add_all([employee, site])
    session.flush()
    start, end = times()
    session.add(Shift(employee_id=employee.id, site_id=site.id, start_time=start, end_time=end))
    session.commit()
    shift = session.scalar(select(Shift))
    assert shift.employee.name == "Demo"
    assert shift.site.name == "Site"
    assert shift.status == "planned"


def test_shift_end_must_be_after_start(session):
    site = Site(name="Site", address="Demo")
    session.add(site)
    session.flush()
    start, end = times()
    session.add(Shift(site_id=site.id, start_time=end, end_time=start))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_absence_requires_existing_employee(session):
    start, end = times()
    session.add(Absence(employee_id=999, start_time=start, end_time=end))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_unassigned_shift(session):
    site = Site(name="Site", address="Demo")
    session.add(site)
    session.flush()
    start, end = times()
    session.add(
        Shift(
            site_id=site.id,
            employee_id=None,
            start_time=start,
            end_time=end,
            status="unassigned",
        )
    )
    session.commit()
    assert session.scalar(select(Shift)).employee_id is None
