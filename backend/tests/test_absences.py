from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.entities import Absence, Base
from app.routers.crud import get_db


@pytest.fixture
def api():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, session_factory
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def create_employee(client, name):
    response = client.post("/api/employees", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def create_site(client):
    response = client.post(
        "/api/sites",
        json={"name": "Demo", "address": "Testikatu 1"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def create_shift(
    client,
    employee_id,
    site_id,
    status="planned",
    start="2027-01-15T08:00:00+02:00",
    end="2027-01-15T12:00:00+02:00",
):
    response = client.post(
        "/api/shifts",
        json={
            "employee_id": employee_id,
            "site_id": site_id,
            "start_time": start,
            "end_time": end,
            "status": status,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def absence_payload(
    employee_id,
    start="2027-01-15T09:00:00+02:00",
    end="2027-01-15T11:00:00+02:00",
    reason="sick",
):
    return {
        "employee_id": employee_id,
        "start_time": start,
        "end_time": end,
        "reason": reason,
    }


def create_absence(client, employee_id, **kwargs):
    return client.post(
        "/api/absences",
        json=absence_payload(employee_id, **kwargs),
    )


def test_absence_releases_only_overlapping_planned_shifts(api):
    client, _ = api
    employee_id = create_employee(client, "A")
    site_id = create_site(client)
    overlapping_id = create_shift(client, employee_id, site_id)
    adjacent_id = create_shift(
        client,
        employee_id,
        site_id,
        start="2027-01-15T12:00:00+02:00",
        end="2027-01-15T15:00:00+02:00",
    )

    response = create_absence(client, employee_id)

    assert response.status_code == 201, response.text
    assert response.json()["released_shift_ids"] == [overlapping_id]
    released = client.get(f"/api/shifts/{overlapping_id}").json()
    assert released["status"] == "unassigned"
    assert released["employee_id"] is None
    assert client.get(f"/api/shifts/{adjacent_id}").json()["employee_id"] == employee_id
    assert len(client.get("/api/absences").json()) == 1


def test_substitute_candidates_and_assignment(api):
    client, _ = api
    original = create_employee(client, "Original")
    free = create_employee(client, "Free")
    busy = create_employee(client, "Busy")
    absent = create_employee(client, "Absent")
    inactive = create_employee(client, "Inactive")
    site_id = create_site(client)
    target_id = create_shift(client, original, site_id)
    create_shift(client, busy, site_id)
    assert create_absence(client, absent).status_code == 201
    assert client.patch(f"/api/employees/{inactive}", json={"active": False}).status_code == 200
    assert create_absence(client, original).status_code == 201

    candidates = client.get(f"/api/shifts/{target_id}/substitutes")
    assert candidates.status_code == 200
    assert candidates.json() == [{"id": free, "name": "Free"}]

    assigned = client.post(
        f"/api/shifts/{target_id}/assign",
        json={"employee_id": free},
    )
    assert assigned.status_code == 200, assigned.text
    assert client.get(f"/api/shifts/{target_id}").json()["employee_id"] == free
    assert client.post(
        f"/api/shifts/{target_id}/assign",
        json={"employee_id": busy},
    ).status_code == 409
    assert client.get(f"/api/shifts/{target_id}/substitutes").status_code == 409


def test_assignment_revalidates_conflicts_without_changing_shift(api):
    client, _ = api
    original = create_employee(client, "Original")
    busy = create_employee(client, "Busy")
    absent = create_employee(client, "Absent")
    site_id = create_site(client)
    target_id = create_shift(client, original, site_id)
    create_shift(client, busy, site_id)
    assert create_absence(client, absent).status_code == 201
    assert create_absence(client, original).status_code == 201
    for employee_id in (busy, absent, 999):
        response = client.post(
            f"/api/shifts/{target_id}/assign",
            json={"employee_id": employee_id},
        )
        assert response.status_code in (404, 409)
        assert client.get(f"/api/shifts/{target_id}").json()["employee_id"] is None


@pytest.mark.parametrize("status", ["in_progress", "completed"])
def test_absence_conflicting_with_non_planned_shift_is_atomic(api, status):
    client, _ = api
    employee_id = create_employee(client, "A")
    site_id = create_site(client)
    planned_id = create_shift(client, employee_id, site_id)
    active_id = create_shift(
        client,
        employee_id,
        site_id,
        status=status,
        start="2027-01-15T12:00:00+02:00",
        end="2027-01-15T15:00:00+02:00",
    )

    response = create_absence(
        client,
        employee_id,
        end="2027-01-15T13:00:00+02:00",
    )

    assert response.status_code == 409
    assert client.get(f"/api/shifts/{planned_id}").json()["employee_id"] == employee_id
    assert client.get(f"/api/shifts/{active_id}").json()["employee_id"] == employee_id
    assert client.get("/api/absences").json() == []


def test_absence_validation_overlap_get_and_delete(api):
    client, _ = api
    employee_id = create_employee(client, "A")
    assert client.post(
        "/api/absences",
        json=absence_payload(
            employee_id,
            start="2027-01-15T11:00:00+02:00",
            end="2027-01-15T09:00:00+02:00",
        ),
    ).status_code == 422
    assert client.post(
        "/api/absences",
        json=absence_payload(
            employee_id,
            start="2027-01-15T09:00:00",
            end="2027-01-15T11:00:00",
        ),
    ).status_code == 422
    assert create_absence(client, 999).status_code == 404

    first = create_absence(client, employee_id)
    assert first.status_code == 201
    absence_id = first.json()["absence"]["id"]
    assert create_absence(client, employee_id).status_code == 409
    assert client.get(f"/api/absences/{absence_id}").status_code == 200
    assert client.delete(f"/api/absences/{absence_id}").status_code == 204
    assert client.get(f"/api/absences/{absence_id}").status_code == 404


def test_deleting_absence_does_not_restore_released_shift(api):
    client, _ = api
    employee_id = create_employee(client, "A")
    site_id = create_site(client)
    shift_id = create_shift(client, employee_id, site_id)
    response = create_absence(client, employee_id)
    absence_id = response.json()["absence"]["id"]

    assert client.delete(f"/api/absences/{absence_id}").status_code == 204
    released = client.get(f"/api/shifts/{shift_id}").json()
    assert released["status"] == "unassigned"
    assert released["employee_id"] is None


def test_absence_boundaries_and_partial_overlap(api):
    client, _ = api
    employee_id = create_employee(client, "A")
    site_id = create_site(client)
    shift_id = create_shift(client, employee_id, site_id)

    adjacent = create_absence(
        client,
        employee_id,
        start="2027-01-15T12:00:00+02:00",
        end="2027-01-15T13:00:00+02:00",
    )
    assert adjacent.status_code == 201
    assert client.get(f"/api/shifts/{shift_id}").json()["employee_id"] == employee_id

    overlapping = create_absence(
        client,
        employee_id,
        start="2027-01-15T11:30:00+02:00",
        end="2027-01-15T12:00:00+02:00",
    )
    assert overlapping.status_code == 201
    released = client.get(f"/api/shifts/{shift_id}").json()
    assert released["employee_id"] is None
    assert released["status"] == "unassigned"


def test_assignment_rejects_invalid_payload(api):
    client, _ = api
    employee_id = create_employee(client, "A")
    site_id = create_site(client)
    shift_id = create_shift(client, None, site_id, status="unassigned")

    assert client.post(
        f"/api/shifts/{shift_id}/assign",
        json={"employee_id": 0},
    ).status_code == 422
    response = client.post(
        f"/api/shifts/{shift_id}/assign",
        json={"employee_id": employee_id},
    )
    assert response.status_code == 200, response.text
