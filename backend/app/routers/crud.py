from datetime import timezone
from typing import TypeVar

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.entities import Absence, Base, Employee, Shift, Site
from app.schemas import (
    EmployeeCreate,
    EmployeeOut,
    EmployeePatch,
    ShiftCreate,
    ShiftOut,
    ShiftPatch,
    SiteCreate,
    SiteOut,
    SitePatch,
)

router = APIRouter(prefix="/api", tags=["Management"])
ModelT = TypeVar("ModelT", bound=Base)


def get_db():
    with SessionLocal() as db:
        yield db


def require(db: Session, model: type[ModelT], item_id: int) -> ModelT:
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return item


def save(db: Session, item: ModelT) -> ModelT:
    try:
        db.add(item)
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Database constraint conflict") from exc


def delete(db: Session, item: Base) -> None:
    try:
        db.delete(item)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Database constraint conflict") from exc


def validate_shift(db: Session, data: dict, exclude_id: int | None = None) -> None:
    if data["end_time"] <= data["start_time"]:
        raise HTTPException(status_code=422, detail="end_time must be after start_time")
    if (data["employee_id"] is None) != (data["status"] == "unassigned"):
        raise HTTPException(
            status_code=422,
            detail="Unassigned status requires no employee; assigned shifts require employee",
        )

    site = require(db, Site, data["site_id"])
    if not site.active:
        raise HTTPException(status_code=409, detail="Site is inactive")

    employee_id = data["employee_id"]
    if employee_id is None:
        return

    employee = require(db, Employee, employee_id)
    if not employee.active:
        raise HTTPException(status_code=409, detail="Employee is inactive")

    overlap = select(Shift.id).where(
        Shift.employee_id == employee_id,
        Shift.start_time < data["end_time"],
        Shift.end_time > data["start_time"],
    )
    if exclude_id is not None:
        overlap = overlap.where(Shift.id != exclude_id)
    if db.scalar(overlap.limit(1)) is not None:
        raise HTTPException(status_code=409, detail="Employee has an overlapping shift")

    absence = select(Absence.id).where(
        Absence.employee_id == employee_id,
        Absence.start_time < data["end_time"],
        Absence.end_time > data["start_time"],
    )
    if db.scalar(absence.limit(1)) is not None:
        raise HTTPException(status_code=409, detail="Employee is absent during the shift")


def lock_employee_assignment(db: Session, employee_id: int | None) -> None:
    if employee_id is not None and db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": employee_id},
        )


def lock_shift(db: Session, shift_id: int) -> None:
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:key)"),
            {"key": -shift_id},
        )


@router.get("/employees", response_model=list[EmployeeOut])
def list_employees(db: Session = Depends(get_db)):
    return db.scalars(select(Employee).order_by(Employee.id)).all()


@router.post("/employees", response_model=EmployeeOut, status_code=201)
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    return save(db, Employee(**payload.model_dump()))


@router.get("/employees/{id}", response_model=EmployeeOut)
def get_employee(id: int, db: Session = Depends(get_db)):
    return require(db, Employee, id)


@router.patch("/employees/{id}", response_model=EmployeeOut)
def update_employee(id: int, payload: EmployeePatch, db: Session = Depends(get_db)):
    lock_employee_assignment(db, id)
    employee = require(db, Employee, id)
    db.refresh(employee)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(employee, key, value)
    return save(db, employee)


@router.delete("/employees/{id}", status_code=204)
def delete_employee(id: int, db: Session = Depends(get_db)):
    lock_employee_assignment(db, id)
    employee = require(db, Employee, id)
    has_shifts = db.scalar(select(Shift.id).where(Shift.employee_id == id).limit(1)) is not None
    has_absences = db.scalar(select(Absence.id).where(Absence.employee_id == id).limit(1)) is not None
    if has_shifts or has_absences:
        raise HTTPException(status_code=409, detail="Employee has shifts or absences; deactivate instead")
    delete(db, employee)
    return Response(status_code=204)


@router.get("/sites", response_model=list[SiteOut])
def list_sites(db: Session = Depends(get_db)):
    return db.scalars(select(Site).order_by(Site.id)).all()


@router.post("/sites", response_model=SiteOut, status_code=201)
def create_site(payload: SiteCreate, db: Session = Depends(get_db)):
    return save(db, Site(**payload.model_dump()))


@router.get("/sites/{id}", response_model=SiteOut)
def get_site(id: int, db: Session = Depends(get_db)):
    return require(db, Site, id)


@router.patch("/sites/{id}", response_model=SiteOut)
def update_site(id: int, payload: SitePatch, db: Session = Depends(get_db)):
    site = require(db, Site, id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(site, key, value)
    return save(db, site)


@router.delete("/sites/{id}", status_code=204)
def delete_site(id: int, db: Session = Depends(get_db)):
    site = require(db, Site, id)
    has_shifts = db.scalar(select(Shift.id).where(Shift.site_id == id).limit(1)) is not None
    if has_shifts:
        raise HTTPException(status_code=409, detail="Site has shifts; deactivate instead")
    delete(db, site)
    return Response(status_code=204)


@router.get("/shifts", response_model=list[ShiftOut])
def list_shifts(db: Session = Depends(get_db)):
    return db.scalars(select(Shift).order_by(Shift.start_time, Shift.id)).all()


@router.post("/shifts", response_model=ShiftOut, status_code=201)
def create_shift(payload: ShiftCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    lock_employee_assignment(db, data["employee_id"])
    validate_shift(db, data)
    return save(db, Shift(**data))


@router.get("/shifts/{id}", response_model=ShiftOut)
def get_shift(id: int, db: Session = Depends(get_db)):
    return require(db, Shift, id)


@router.patch("/shifts/{id}", response_model=ShiftOut)
def update_shift(id: int, payload: ShiftPatch, db: Session = Depends(get_db)):
    lock_shift(db, id)
    shift = require(db, Shift, id)
    db.refresh(shift)
    data = {
        field: getattr(shift, field)
        for field in ("employee_id", "site_id", "start_time", "end_time", "status")
    }
    data.update(payload.model_dump(exclude_unset=True))

    if db.get_bind().dialect.name == "sqlite":
        for field in ("start_time", "end_time"):
            if data[field].tzinfo is None:
                data[field] = data[field].replace(tzinfo=timezone.utc)

    for employee_id in sorted({value for value in (shift.employee_id, data["employee_id"]) if value is not None}):
        lock_employee_assignment(db, employee_id)
    db.refresh(shift)
    data.update(
        {
            field: getattr(shift, field)
            for field in ("employee_id", "site_id", "start_time", "end_time", "status")
            if field not in payload.model_fields_set
        }
    )
    if db.get_bind().dialect.name == "sqlite":
        for field in ("start_time", "end_time"):
            if data[field].tzinfo is None:
                data[field] = data[field].replace(tzinfo=timezone.utc)
    validate_shift(db, data, exclude_id=id)
    for field, value in data.items():
        setattr(shift, field, value)
    return save(db, shift)


@router.delete("/shifts/{id}", status_code=204)
def delete_shift(id: int, db: Session = Depends(get_db)):
    lock_shift(db, id)
    shift = require(db, Shift, id)
    if shift.employee_id is not None:
        lock_employee_assignment(db, shift.employee_id)
        db.refresh(shift)
    delete(db, shift)
    return Response(status_code=204)
