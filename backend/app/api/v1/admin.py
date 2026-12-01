from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, hash_password, require_role
from app.middleware.rate_limit import _get_client_ip
from app.models.audit_event import AuditEvent
from app.models.complaint import Complaint
from app.models.department import Department
from app.models.officer_profile import OfficerProfile
from app.models.user import User
from app.schemas.admin import (
    AuditLogResponse,
    DepartmentCreate,
    DepartmentResponse,
    MetricsResponse,
    OfficerCreate,
    OfficerResponse,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

_SENSITIVE_KEYS = {"password", "password_hash", "token", "secret", "csrf_token", "session"}


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[0] if local else "*"
    return f"{prefix}***@{domain}"


def _redact_details(details: str | None) -> str | None:
    if not details:
        return None
    try:
        parsed = json.loads(details)
        if isinstance(parsed, dict):
            redacted = {
                k: ("[REDACTED]" if k.lower() in _SENSITIVE_KEYS else v)
                for k, v in parsed.items()
            }
            return json.dumps(redacted)
    except Exception:
        pass
    return details


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics(
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    """Return real aggregated grievance metrics from the database (admin only)."""
    total = db.query(func.count(Complaint.id)).scalar() or 0

    status_rows = db.query(Complaint.status, func.count(Complaint.id)).group_by(Complaint.status).all()
    by_status = {s: count for s, count in status_rows if s}

    cat_rows = db.query(Complaint.category, func.count(Complaint.id)).group_by(Complaint.category).all()
    by_category = {(c or "uncategorized"): count for c, count in cat_rows}

    dept_rows = (
        db.query(Department.name, func.count(Complaint.id))
        .join(Complaint, Complaint.assigned_department_id == Department.id)
        .group_by(Department.name)
        .all()
    )
    by_department = {name: count for name, count in dept_rows}
    unassigned_count = (
        db.query(func.count(Complaint.id))
        .filter(Complaint.assigned_department_id.is_(None))
        .scalar()
        or 0
    )
    if unassigned_count > 0:
        by_department["Unassigned"] = unassigned_count

    return MetricsResponse(
        total=total,
        by_status=by_status,
        by_category=by_category,
        by_department=by_department,
    )


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def get_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    """Return paginated redacted audit events (admin only; IP addresses omitted)."""
    events = (
        db.query(AuditEvent)
        .order_by(AuditEvent.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    actor_ids = {e.actor_id for e in events}
    users = db.query(User).filter(User.id.in_(actor_ids)).all() if actor_ids else []
    user_map = {u.id: f"{_mask_email(u.email)} ({u.role})" for u in users}

    return [
        AuditLogResponse(
            id=e.id,
            actor_id=e.actor_id,
            actor_label=user_map.get(e.actor_id, "unknown"),
            action=e.action,
            resource_type=e.resource_type,
            resource_id=e.resource_id,
            details=_redact_details(e.details),
            created_at=e.created_at,
        )
        for e in events
    ]


@router.get("/departments", response_model=list[DepartmentResponse])
def list_departments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all civic departments (available to authenticated users)."""
    return db.query(Department).order_by(Department.name.asc()).all()


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    request: Request,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    """Create a new department (admin only)."""
    name = payload.name.strip()
    existing = db.query(Department).filter(func.lower(Department.name) == name.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A department with this name already exists.",
        )

    dept = Department(
        id=str(uuid.uuid4()),
        name=name,
        description=payload.description.strip() if payload.description else None,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="department_created",
        resource_type="department",
        resource_id=dept.id,
        details={"name": dept.name},
        ip_address=_get_client_ip(request),
    )
    return dept


@router.get("/officers", response_model=list[OfficerResponse])
def list_officers(
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    """List all officer profiles with user and department details (admin only)."""
    return db.query(OfficerProfile).all()


@router.post("/officers", response_model=OfficerResponse, status_code=status.HTTP_201_CREATED)
def create_officer(
    payload: OfficerCreate,
    request: Request,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    """Create a new officer account and assign to a department (admin only)."""
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    user = User(
        id=str(uuid.uuid4()),
        email=email_norm,
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        role="officer",
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = OfficerProfile(
        id=str(uuid.uuid4()),
        user_id=user.id,
        department_id=dept.id,
        designation=payload.designation.strip() if payload.designation else "Grievance Officer",
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="officer_created",
        resource_type="officer_profile",
        resource_id=profile.id,
        details={"department": dept.name},
        ip_address=_get_client_ip(request),
    )
    return profile
