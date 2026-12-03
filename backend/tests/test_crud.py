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
def client():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_db():
        with session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def create_employee_and_site(client):
    employee_response = client.post("/api/employees", json={"name": "Test Worker"})
    assert employee_response.status_code == 201
    site_response = client.post(
        "/api/sites",
        json={"name": "Test Site", "address": "Demo Street 1"},
    )
    assert site_response.status_code == 201
    return employee_response.json()["id"], site_response.json()["id"]


def shift_payload(
    employee_id,
    site_id,
    start="2027-01-15T08:00:00+02:00",
    end="2027-01-15T12:00:00+02:00",
    status="planned",
):
    return {
        "employee_id": employee_id,
        "site_id": site_id,
        "start_time": start,
        "end_time": end,
        "status": status,
    }


def test_employee_crud_and_validation(client):
    employee_id, _ = create_employee_and_site(client)
    assert client.get("/api/employees").json()[0]["name"] == "Test Worker"
    assert client.get(f"/api/employees/{employee_id}").status_code == 200
    updated = client.patch(f"/api/employees/{employee_id}", json={"name": "  New Name "})
    assert updated.status_code == 200
    assert updated.json()["name"] == "New Name"
    assert client.patch(f"/api/employees/{employee_id}", json={"name": " "}).status_code == 422
    assert client.patch(f"/api/employees/{employee_id}", json={"active": None}).status_code == 422
    assert client.delete(f"/api/employees/{employee_id}").status_code == 204
    assert client.get(f"/api/employees/{employee_id}").status_code == 404


def test_site_crud_and_validation(client):
    _, site_id = create_employee_and_site(client)
    assert client.get("/api/sites").json()[0]["name"] == "Test Site"
    assert client.get(f"/api/sites/{site_id}").status_code == 200
    updated = client.patch(f"/api/sites/{site_id}", json={"address": "Updated 2"})
    assert updated.status_code == 200
    assert updated.json()["address"] == "Updated 2"
    assert client.patch(f"/api/sites/{site_id}", json={"name": " "}).status_code == 422
    assert client.delete(f"/api/sites/{site_id}").status_code == 204
    assert client.get(f"/api/sites/{site_id}").status_code == 404


def test_shift_crud_and_overlap_validation(client):
    employee_id, site_id = create_employee_and_site(client)
    created = client.post("/api/shifts", json=shift_payload(employee_id, site_id))
    assert created.status_code == 201, created.text
    shift_id = created.json()["id"]
    assert client.get("/api/shifts").status_code == 200
    assert client.get(f"/api/shifts/{shift_id}").status_code == 200

    overlap = client.post(
        "/api/shifts",
        json=shift_payload(
            employee_id,
            site_id,
            "2027-01-15T11:00:00+02:00",
            "2027-01-15T13:00:00+02:00",
        ),
    )
    assert overlap.status_code == 409

    adjacent = client.post(
        "/api/shifts",
        json=shift_payload(
            employee_id,
            site_id,
            "2027-01-15T12:00:00+02:00",
            "2027-01-15T14:00:00+02:00",
        ),
    )
    assert adjacent.status_code == 201

    update_overlap = client.patch(
        f"/api/shifts/{shift_id}",
        json={"end_time": "2027-01-15T12:30:00+02:00"},
    )
    assert update_overlap.status_code == 409
    assert client.delete(f"/api/shifts/{shift_id}").status_code == 204
    assert client.get(f"/api/shifts/{shift_id}").status_code == 404


def test_shift_validation_and_unassigned_shift(client):
    employee_id, site_id = create_employee_and_site(client)
    assert client.post(
        "/api/shifts",
        json=shift_payload(
            employee_id,
            site_id,
            "2027-01-15T12:00:00+02:00",
            "2027-01-15T08:00:00+02:00",
        ),
    ).status_code == 422
    assert client.post(
        "/api/shifts",
        json=shift_payload(
            employee_id,
            site_id,
            "2027-01-15T08:00:00",
            "2027-01-15T12:00:00",
        ),
    ).status_code == 422
    assert client.post("/api/shifts", json=shift_payload(999, site_id)).status_code == 404
    assert client.post(
        "/api/shifts",
        json=shift_payload(None, site_id, status="planned"),
    ).status_code == 422

    unassigned = client.post(
        "/api/shifts",
        json=shift_payload(None, site_id, status="unassigned"),
    )
    assert unassigned.status_code == 201
    shift_id = unassigned.json()["id"]
    assigned = client.patch(
        f"/api/shifts/{shift_id}",
        json={"employee_id": employee_id, "status": "planned"},
    )
    assert assigned.status_code == 200
    unassigned_again = client.patch(
        f"/api/shifts/{shift_id}",
        json={"employee_id": None, "status": "unassigned"},
    )
    assert unassigned_again.status_code == 200


def test_referenced_records_cannot_be_deleted_and_inactive_employee_cannot_be_assigned(client):
    employee_id, site_id = create_employee_and_site(client)
    assert client.post(
        "/api/shifts", json=shift_payload(employee_id, site_id)
    ).status_code == 201
    assert client.delete(f"/api/employees/{employee_id}").status_code == 409
    assert client.delete(f"/api/sites/{site_id}").status_code == 409

    assert client.patch(f"/api/employees/{employee_id}", json={"active": False}).status_code == 200
    inactive_employee_shift = client.post(
        "/api/shifts",
        json=shift_payload(
            employee_id,
            site_id,
            "2027-01-16T08:00:00+02:00",
            "2027-01-16T12:00:00+02:00",
        ),
    )
    assert inactive_employee_shift.status_code == 409


def test_inactive_site_and_absence_conflict(client):
    employee_id, site_id = create_employee_and_site(client)
    assert client.patch(f"/api/sites/{site_id}", json={"active": False}).status_code == 200
    inactive_site_shift = client.post(
        "/api/shifts", json=shift_payload(employee_id, site_id)
    )
    assert inactive_site_shift.status_code == 409
    assert client.patch(f"/api/sites/{site_id}", json={"active": True}).status_code == 200

    db_override = app.dependency_overrides[get_db]()
    db = next(db_override)
    db.add(
        Absence(
            employee_id=employee_id,
            start_time=datetime.fromisoformat("2027-01-15T07:00:00+02:00"),
            end_time=datetime.fromisoformat("2027-01-15T17:00:00+02:00"),
            reason="sick",
        )
    )
    db.commit()
    db_override.close()

    absence_conflict = client.post(
        "/api/shifts", json=shift_payload(employee_id, site_id)
    )
    assert absence_conflict.status_code == 409
