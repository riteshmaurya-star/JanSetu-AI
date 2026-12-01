from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

from app.schemas.auth import UserResponse


class MetricsResponse(BaseModel):
    total: int = 0
    by_status: dict[str, int] = {}
    by_category: dict[str, int] = {}
    by_department: dict[str, int] = {}


class AuditLogResponse(BaseModel):
    id: str
    actor_id: str
    actor_label: Optional[str] = None
    action: str
    resource_type: str
    resource_id: str
    details: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)


class DepartmentResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class OfficerCreate(BaseModel):
    email: EmailStr
    display_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    department_id: str
    designation: Optional[str] = Field(default="Grievance Officer", max_length=255)


class OfficerResponse(BaseModel):
    id: str
    user_id: str
    department_id: str
    designation: Optional[str] = None
    user: Optional[UserResponse] = None
    department: Optional[DepartmentResponse] = None

    model_config = {"from_attributes": True}
