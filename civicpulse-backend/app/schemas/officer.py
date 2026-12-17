from typing import Literal
from pydantic import BaseModel, EmailStr, Field

OfficerStatusLiteral = Literal["Active", "Field Duty", "Overloaded", "Off Duty"]


class OfficerOut(BaseModel):
    id: str
    name: str
    designation: str
    department: str
    ward_coverage: list[str]
    email: str
    phone: str
    status: str
    active_cases: int
    max_capacity: int
    resolved_this_month: int
    avg_resolution_hours: float
    sla_compliance_pct: int


class OfficerCreate(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    designation: str = Field(min_length=3, max_length=120)
    department: str = Field(min_length=3, max_length=120)
    ward_coverage: list[str] = Field(min_length=1)
    email: EmailStr
    phone: str = Field(min_length=6, max_length=40)
    max_capacity: int = Field(default=8, ge=1, le=30)


class OfficerUpdate(BaseModel):
    status: OfficerStatusLiteral | None = None
    max_capacity: int | None = Field(default=None, ge=1, le=30)


class CategoryOut(BaseModel):
    id: str
    name: str
    department: str
    default_sla_hours: int
    description: str


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    department: str = Field(min_length=3, max_length=120)
    default_sla_hours: int = Field(default=24, ge=1, le=168)
    description: str = Field(default="", max_length=255)
