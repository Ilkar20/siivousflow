from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EmployeeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value


class EmployeePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Name cannot be null")
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value

    @field_validator("active")
    @classmethod
    def active_cannot_be_null(cls, value: bool | None) -> bool:
        if value is None:
            raise ValueError("Active cannot be null")
        return value


class EmployeeOut(EmployeeCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


class SiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    address: str = Field(min_length=1, max_length=250)
    active: bool = True

    @field_validator("name", "address")
    @classmethod
    def clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value


class SitePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    address: str | None = Field(default=None, min_length=1, max_length=250)
    active: bool | None = None

    @field_validator("name", "address")
    @classmethod
    def clean_text(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Value cannot be null")
        value = value.strip()
        if not value:
            raise ValueError("Value cannot be blank")
        return value

    @field_validator("active")
    @classmethod
    def active_cannot_be_null(cls, value: bool | None) -> bool:
        if value is None:
            raise ValueError("Active cannot be null")
        return value


class SiteOut(SiteCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int


def require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Times must include timezone offset")
    return value.astimezone(timezone.utc)


class ShiftCreate(BaseModel):
    employee_id: int | None = Field(default=None, gt=0)
    site_id: int = Field(gt=0)
    start_time: datetime
    end_time: datetime
    status: str = Field(default="planned", pattern="^(planned|in_progress|completed|unassigned)$")

    @field_validator("start_time", "end_time")
    @classmethod
    def require_aware_time(cls, value: datetime) -> datetime:
        return require_timezone(value)

    @model_validator(mode="after")
    def validate_shift(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        if (self.employee_id is None) != (self.status == "unassigned"):
            raise ValueError("Unassigned status requires no employee; assigned shifts require employee")
        return self


class ShiftPatch(BaseModel):
    employee_id: int | None = Field(default=None, gt=0)
    site_id: int | None = Field(default=None, gt=0)
    start_time: datetime | None = None
    end_time: datetime | None = None
    status: str | None = Field(
        default=None, pattern="^(planned|in_progress|completed|unassigned)$"
    )

    @field_validator("start_time", "end_time")
    @classmethod
    def require_aware_time(cls, value: datetime | None) -> datetime | None:
        if value is None:
            raise ValueError("Time cannot be null")
        return require_timezone(value)

    @model_validator(mode="after")
    def reject_null_non_nullable_fields(self):
        for field in ("site_id", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ShiftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int | None
    site_id: int
    start_time: datetime
    end_time: datetime
    status: str
