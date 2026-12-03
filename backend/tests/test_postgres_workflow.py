"""PostgreSQL integration and concurrency checks for the disposable test database."""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.models.entities import Absence, Employee, Shift, Site
from app.routers.crud import get_db

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_DATABASE_URL is required",
)

START = "2027-01-15T08:00:00+02:00"
END = "2027-01-15T12:00:00+02:00"


@pytest.fixture
def postgres_test_context():
    if not TEST_DATABASE_URL.startswith("postgresql+"):
        pytest.skip("Requires a PostgreSQL test database")
    database_name = TEST_DATABASE_URL.rsplit("/", 1)[-1].split("?", 1)[0]
    if database_name != "siivousflow_test":
        pytest.fail("Refusing to run against a database other than siivousflow_test")

    engine = create_engine(TEST_DATABASE_URL, pool_size=10, max_overflow=10)
    required_tables = {"employees", "sites", "shifts", "absences", "alembic_version"}
    assert required_tables <= set(inspect(engine).get_table_names())
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with session_factory() as session:
            yield session

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    prefix = f"pg-{uuid.uuid4().hex[:12]}"
    with session_factory.begin() as session:
        original = Employee(name=f"{prefix}-original")
        replacement = Employee(name=f"{prefix}-replacement")
        site = Site(name=f"{prefix}-site", address="Kuvitteellinen 1")
        session.add_all([original, replacement, site])
        session.flush()
        ids = (original.id, replacement.id, site.id)

    try:
        yield TestClient(app), session_factory, ids
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        try:
            with session_factory.begin() as session:
                session.query(Shift).filter(Shift.site_id == ids[2]).delete(
                    synchronize_session=False
                )
                session.query(Absence).filter(
                    Absence.employee_id.in_(ids[:2])
                ).delete(synchronize_session=False)
                session.query(Site).filter(Site.id == ids[2]).delete(
                    synchronize_session=False
                )
                session.query(Employee).filter(Employee.id.in_(ids[:2])).delete(
                    synchronize_session=False
                )
        finally:
            engine.dispose()


def create_shift(client, employee_id, site_id):
    return client.post(
        "/api/shifts",
        json={
            "employee_id": employee_id,
            "site_id": site_id,
            "start_time": START,
            "end_time": END,
            "status": "planned",
        },
    )


def test_postgres_absence_reassignment(postgres_test_context):
    client, session_factory, (original, replacement, site) = postgres_test_context
    created = create_shift(client, original, site)
    assert created.status_code == 201, created.text
    shift_id = created.json()["id"]

    absence = client.post(
        "/api/absences",
        json={
            "employee_id": original,
            "start_time": START,
            "end_time": END,
            "reason": "sick",
        },
    )
    assert absence.status_code == 201, absence.text
    assert shift_id in absence.json()["released_shift_ids"]

    candidates = client.get(f"/api/shifts/{shift_id}/substitutes")
    assert candidates.status_code == 200
    assert replacement in [candidate["id"] for candidate in candidates.json()]

    assigned = client.post(
        f"/api/shifts/{shift_id}/assign",
        json={"employee_id": replacement},
    )
    assert assigned.status_code == 200, assigned.text
    with session_factory() as session:
        shift = session.get(Shift, shift_id)
        assert shift is not None
        assert shift.employee_id == replacement
        assert shift.status == "planned"


def test_concurrent_overlapping_shift_creation_only_succeeds_once(
    postgres_test_context,
):
    client, session_factory, (employee_id, _, site_id) = postgres_test_context
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(create_shift, client, employee_id, site_id)
            for _ in range(2)
        ]
        results = [future.result() for future in futures]

    assert sorted(result.status_code for result in results) == [201, 409], [
        (result.status_code, result.text) for result in results
    ]
    with session_factory() as session:
        shifts = session.scalars(
            select(Shift).where(Shift.employee_id == employee_id)
        ).all()
        assert len(shifts) == 1


def test_concurrent_assignment_only_succeeds_once(postgres_test_context):
    client, _, (original, replacement, site) = postgres_test_context
    created = client.post(
        "/api/shifts",
        json={
            "employee_id": None,
            "site_id": site,
            "start_time": START,
            "end_time": END,
            "status": "unassigned",
        },
    )
    assert created.status_code == 201, created.text
    shift_id = created.json()["id"]

    def assign(employee_id):
        return client.post(
            f"/api/shifts/{shift_id}/assign",
            json={"employee_id": employee_id},
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(assign, employee_id)
            for employee_id in (original, replacement)
        ]
        results = [future.result() for future in futures]

    assert sorted(result.status_code for result in results) == [200, 409], [
        (result.status_code, result.text) for result in results
    ]
