"""Idempotent fictional sample data for local demo only.

Run after `alembic upgrade head`: python -m app.seed
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Absence, Employee, Shift, Site

EMPLOYEES = [
    "Aino Malli",
    "Mikko Esimerkki",
    "Sara Testaaja",
    "Leo Demo",
    "Emilia Koe",
    "Oskari Kuvitteellinen",
]
SITES = [
    ("Toimisto Aurora", "Mallikatu 1, Helsinki"),
    ("Kauppakeskus Demo", "Esimerkkitie 12, Espoo"),
    ("Päiväkoti Tähti", "Kuvitteellinenkuja 5, Vantaa"),
    ("Toimisto Koivu", "Testipolku 8, Helsinki"),
]


def seed():
    with SessionLocal.begin() as session:
        if (
            session.scalar(select(Employee.id).limit(1)) is not None
            or session.scalar(select(Site.id).limit(1)) is not None
        ):
            print("Seed skipped: existing employees or sites (no changes made).")
            return

        employees = [Employee(name=name) for name in EMPLOYEES]
        sites = [Site(name=name, address=address) for name, address in SITES]
        session.add_all(employees + sites)
        session.flush()

        tz = timezone(timedelta(hours=2))
        day = datetime(2027, 1, 15, tzinfo=tz)

        def at(hour):
            return day.replace(hour=hour)

        session.add_all(
            [
                Shift(
                    employee_id=employees[0].id,
                    site_id=sites[0].id,
                    start_time=at(8),
                    end_time=at(12),
                    status="planned",
                ),
                Shift(
                    employee_id=employees[1].id,
                    site_id=sites[1].id,
                    start_time=at(9),
                    end_time=at(13),
                    status="planned",
                ),
                Shift(
                    employee_id=employees[2].id,
                    site_id=sites[2].id,
                    start_time=at(7),
                    end_time=at(11),
                    status="planned",
                ),
                Shift(
                    employee_id=employees[3].id,
                    site_id=sites[3].id,
                    start_time=at(12),
                    end_time=at(16),
                    status="planned",
                ),
                Shift(
                    employee_id=None,
                    site_id=sites[0].id,
                    start_time=at(13),
                    end_time=at(17),
                    status="unassigned",
                ),
                Absence(
                    employee_id=employees[4].id,
                    start_time=at(7),
                    end_time=at(17),
                    reason="sick",
                ),
            ]
        )
    print("Seed completed: 6 employees, 4 sites, 5 shifts, 1 absence.")


if __name__ == "__main__":
    seed()
