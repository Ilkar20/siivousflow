from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models import Absence, Employee, Shift, Site

router = APIRouter(prefix="/api/demo", tags=["Demo data"])


@router.get("/summary")
def summary():
    try:
        with SessionLocal() as db:
            return {
                "employees": db.scalar(select(func.count()).select_from(Employee)),
                "sites": db.scalar(select(func.count()).select_from(Site)),
                "shifts": db.scalar(select(func.count()).select_from(Shift)),
                "absences": db.scalar(select(func.count()).select_from(Absence)),
                "unassigned_shifts": db.scalar(
                    select(func.count()).select_from(Shift).where(Shift.employee_id.is_(None))
                ),
            }
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503, detail="Demo data unavailable; run migrations and seed"
        ) from exc
