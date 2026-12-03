"""Absence and substitute workflows with atomic writes."""

from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.entities import Absence, Employee, Shift
from app.routers.crud import (
    get_db,
    lock_employee_assignment,
    lock_shift,
    require,
    validate_shift,
)
from app.schemas import require_timezone

router = APIRouter(prefix="/api", tags=["Absences and substitutes"])


class AbsenceCreate(BaseModel):
    employee_id: int = Field(gt=0)
    start_time: datetime
    end_time: datetime
    reason: Literal["sick", "personal", "other"] = "sick"

    @model_validator(mode="after")
    def validate_absence(self):
        self.start_time = require_timezone(self.start_time)
        self.end_time = require_timezone(self.end_time)
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class AbsenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    start_time: datetime
    end_time: datetime
    reason: str


class SubstituteOut(BaseModel):
    id: int
    name: str


class AssignRequest(BaseModel):
    employee_id: int = Field(gt=0)


class AssignmentOut(BaseModel):
    shift_id: int
    employee_id: int
    status: str


class AbsenceResult(BaseModel):
    absence: AbsenceOut
    released_shift_ids: list[int]


def commit_or_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Database constraint conflict") from exc


@router.get("/absences", response_model=list[AbsenceOut])
def list_absences(db: Session = Depends(get_db)):
    return db.scalars(select(Absence).order_by(Absence.start_time, Absence.id)).all()


@router.get("/absences/{absence_id}", response_model=AbsenceOut)
def get_absence(absence_id: int, db: Session = Depends(get_db)):
    return require(db, Absence, absence_id)


@router.post("/absences", response_model=AbsenceResult, status_code=201)
def create_absence(payload: AbsenceCreate, db: Session = Depends(get_db)):
    lock_employee_assignment(db, payload.employee_id)
    employee = require(db, Employee, payload.employee_id)
    db.refresh(employee)
    if not employee.active:
        raise HTTPException(status_code=409, detail="Employee is inactive")

    overlapping_absence = db.scalar(
        select(Absence.id)
        .where(
            Absence.employee_id == employee.id,
            Absence.start_time < payload.end_time,
            Absence.end_time > payload.start_time,
        )
        .limit(1)
    )
    if overlapping_absence is not None:
        raise HTTPException(status_code=409, detail="Employee already has an overlapping absence")

    shifts = db.scalars(
        select(Shift)
        .where(
            Shift.employee_id == employee.id,
            Shift.start_time < payload.end_time,
            Shift.end_time > payload.start_time,
        )
        .order_by(Shift.id)
    ).all()
    if any(shift.status != "planned" for shift in shifts):
        raise HTTPException(
            status_code=409,
            detail="Absence overlaps an in-progress or completed shift; resolve manually",
        )

    absence = Absence(**payload.model_dump())
    db.add(absence)
    released_shift_ids = []
    for shift in shifts:
        shift.employee_id = None
        shift.status = "unassigned"
        released_shift_ids.append(shift.id)

    commit_or_conflict(db)
    db.refresh(absence)
    return {"absence": absence, "released_shift_ids": released_shift_ids}


@router.delete("/absences/{absence_id}", status_code=204)
def delete_absence(absence_id: int, db: Session = Depends(get_db)):
    absence = require(db, Absence, absence_id)
    lock_employee_assignment(db, absence.employee_id)
    db.expire_all()
    absence = require(db, Absence, absence_id)
    db.delete(absence)
    commit_or_conflict(db)
    return Response(status_code=204)


@router.get("/shifts/{shift_id}/substitutes", response_model=list[SubstituteOut])
def available_substitutes(shift_id: int, db: Session = Depends(get_db)):
    shift = require(db, Shift, shift_id)
    if shift.status != "unassigned" or shift.employee_id is not None:
        raise HTTPException(status_code=409, detail="Shift is not unassigned")

    employees = db.scalars(
        select(Employee)
        .where(Employee.active.is_(True))
        .order_by(Employee.name, Employee.id)
    ).all()
    substitutes = []
    for employee in employees:
        overlapping_shift = db.scalar(
            select(Shift.id)
            .where(
                Shift.employee_id == employee.id,
                Shift.start_time < shift.end_time,
                Shift.end_time > shift.start_time,
            )
            .limit(1)
        )
        overlapping_absence = db.scalar(
            select(Absence.id)
            .where(
                Absence.employee_id == employee.id,
                Absence.start_time < shift.end_time,
                Absence.end_time > shift.start_time,
            )
            .limit(1)
        )
        if overlapping_shift is None and overlapping_absence is None:
            substitutes.append({"id": employee.id, "name": employee.name})
    return substitutes


@router.post("/shifts/{shift_id}/assign", response_model=AssignmentOut)
def assign_substitute(
    shift_id: int,
    payload: AssignRequest,
    db: Session = Depends(get_db),
):
    lock_shift(db, shift_id)
    lock_employee_assignment(db, payload.employee_id)
    db.expire_all()
    shift = require(db, Shift, shift_id)
    if shift.status != "unassigned" or shift.employee_id is not None:
        raise HTTPException(status_code=409, detail="Shift has already been assigned")

    data = {
        "employee_id": payload.employee_id,
        "site_id": shift.site_id,
        "start_time": shift.start_time,
        "end_time": shift.end_time,
        "status": "planned",
    }
    validate_shift(db, data, exclude_id=shift_id)
    shift.employee_id = payload.employee_id
    shift.status = "planned"
    commit_or_conflict(db)
    db.refresh(shift)
    return {
        "shift_id": shift.id,
        "employee_id": shift.employee_id,
        "status": shift.status,
    }
