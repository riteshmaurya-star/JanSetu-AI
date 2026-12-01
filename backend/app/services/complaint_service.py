from __future__ import annotations

import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.ai_assessment import AIAssessment
from app.models.assignment import Assignment
from app.models.complaint import Complaint
from app.models.department import Department
from app.models.officer_profile import OfficerProfile
from app.models.status_history import StatusHistory
from app.models.user import User
from app.schemas.complaint import ComplaintCreate

VALID_TRANSITIONS: dict[str, list[str]] = {
    "submitted": ["assigned", "rejected"],
    "assigned": ["under_review", "rejected"],
    "under_review": ["in_progress", "rejected"],
    "in_progress": ["resolved", "rejected"],
    "resolved": ["reopened"],
    "reopened": ["assigned"],
}

ALL_STATUSES = {
    "submitted",
    "assigned",
    "under_review",
    "in_progress",
    "resolved",
    "reopened",
    "rejected",
}

ALLOWED_CATEGORIES = {
    "roads_transport",
    "water_supply",
    "electricity",
    "sanitation",
    "public_safety",
    "other",
}

_predictor = None


def get_ai_predictor():
    """Lazy-load the grievance predictor (uses zero-dep LiteGrievancePredictor for serverless compatibility)."""
    global _predictor
    if _predictor is not None:
        return _predictor

    try:
        from app.services.ai_inference import LiteGrievancePredictor

        _predictor = LiteGrievancePredictor.load_default()
        return _predictor
    except FileNotFoundError:
        repo_root = Path(__file__).resolve().parents[3]
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))

        from ai.inference.predictor import GrievancePredictor

        _predictor = GrievancePredictor.load_default()
        return _predictor


def run_ai_prediction(title: str, description: str) -> dict:
    """Run the trained AI model + hazard priority rules on combined complaint text."""
    combined_text = f"{title}. {description}".strip()
    predictor = get_ai_predictor()
    return predictor.predict(combined_text)


def generate_reference_id(db: Session) -> str:
    """Generate a unique reference ID in the format JS-YYYY-NNNNNN."""
    year = datetime.now(timezone.utc).year
    prefix = f"JS-{year}-"

    last = (
        db.query(Complaint.reference_id)
        .filter(Complaint.reference_id.like(f"{prefix}%"))
        .order_by(Complaint.reference_id.desc())
        .first()
    )

    if last and last[0]:
        match = re.search(r"(\d{6})$", last[0])
        next_num = int(match.group(1)) + 1 if match else 1
    else:
        next_num = 1

    return f"{prefix}{next_num:06d}"


def create_complaint(
    db: Session,
    citizen_id: str,
    data: ComplaintCreate,
) -> Complaint:
    """Create a new complaint with AI assessment and initial status history."""
    reference_id = generate_reference_id(db)
    ai_result = run_ai_prediction(data.title, data.description)

    chosen_category = (
        data.category
        if data.category and data.category in ALLOWED_CATEGORIES
        else ai_result["suggested_category"]
    )

    complaint = Complaint(
        id=str(uuid.uuid4()),
        reference_id=reference_id,
        citizen_id=citizen_id,
        title=data.title.strip(),
        description=data.description.strip(),
        category=chosen_category,
        priority=ai_result["suggested_priority"],
        status="submitted",
        location_text=data.location_text.strip() if data.location_text else None,
        location_lat=data.location_lat,
        location_lng=data.location_lng,
    )
    db.add(complaint)
    db.flush()

    assessment = AIAssessment(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        suggested_category=ai_result["suggested_category"],
        confidence=ai_result["confidence"],
        model_version=ai_result["model_version"],
        manual_review_required=ai_result["manual_review_required"],
        suggested_priority=ai_result["suggested_priority"],
    )
    db.add(assessment)

    history = StatusHistory(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        old_status=None,
        new_status="submitted",
        changed_by_id=citizen_id,
        note="Complaint submitted",
    )
    db.add(history)

    db.commit()
    db.refresh(complaint)
    return complaint


def get_complaints_for_citizen(
    db: Session,
    citizen_id: str,
    skip: int = 0,
    limit: int = 50,
    status_filter: str | None = None,
    search: str | None = None,
) -> list[Complaint]:
    """Return complaints belonging strictly to the citizen."""
    query = db.query(Complaint).filter(Complaint.citizen_id == citizen_id)

    if status_filter and status_filter in ALL_STATUSES:
        query = query.filter(Complaint.status == status_filter)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Complaint.title.ilike(pattern))
            | (Complaint.description.ilike(pattern))
            | (Complaint.reference_id.ilike(pattern))
        )

    return query.order_by(Complaint.created_at.desc()).offset(skip).limit(limit).all()


def get_complaints_for_officer(
    db: Session,
    officer_id: str,
    department_id: str | None,
    skip: int = 0,
    limit: int = 50,
    status_filter: str | None = None,
    priority_filter: str | None = None,
    search: str | None = None,
) -> list[Complaint]:
    """Return complaints assigned to the officer or the officer's department."""
    query = db.query(Complaint)

    if department_id:
        query = query.filter(
            (Complaint.assigned_officer_id == officer_id)
            | (Complaint.assigned_department_id == department_id)
        )
    else:
        query = query.filter(Complaint.assigned_officer_id == officer_id)

    if status_filter and status_filter in ALL_STATUSES:
        query = query.filter(Complaint.status == status_filter)

    if priority_filter and priority_filter in {"low", "medium", "high", "critical"}:
        query = query.filter(Complaint.priority == priority_filter)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Complaint.title.ilike(pattern))
            | (Complaint.description.ilike(pattern))
            | (Complaint.reference_id.ilike(pattern))
        )

    return query.order_by(Complaint.created_at.desc()).offset(skip).limit(limit).all()


def get_all_complaints(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    status_filter: str | None = None,
    priority_filter: str | None = None,
    search: str | None = None,
) -> list[Complaint]:
    """Return all complaints (admin view)."""
    query = db.query(Complaint)

    if status_filter and status_filter in ALL_STATUSES:
        query = query.filter(Complaint.status == status_filter)

    if priority_filter and priority_filter in {"low", "medium", "high", "critical"}:
        query = query.filter(Complaint.priority == priority_filter)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Complaint.title.ilike(pattern))
            | (Complaint.description.ilike(pattern))
            | (Complaint.reference_id.ilike(pattern))
        )

    return query.order_by(Complaint.created_at.desc()).offset(skip).limit(limit).all()


def get_complaint_detail(db: Session, complaint_id: str) -> Complaint | None:
    """Return a single complaint with relationships loaded."""
    return db.query(Complaint).filter(Complaint.id == complaint_id).first()


def user_can_access_complaint(db: Session, user: User, complaint: Complaint) -> bool:
    """Check strict RBAC + ownership/assignment rules for reading a complaint."""
    if user.role == "admin":
        return True
    if user.role == "citizen":
        return complaint.citizen_id == user.id
    if user.role == "officer":
        if complaint.assigned_officer_id == user.id:
            return True
        profile = db.query(OfficerProfile).filter(OfficerProfile.user_id == user.id).first()
        if profile and complaint.assigned_department_id == profile.department_id:
            return True
        return False
    return False


def update_status(
    db: Session,
    complaint_id: str,
    actor_id: str,
    new_status: str,
    note: str | None = None,
    rejection_reason: str | None = None,
) -> Complaint:
    """Update complaint status after validating transitions and rejection rules."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if complaint is None:
        raise ValueError("Complaint not found")

    if new_status not in ALL_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'")

    allowed = VALID_TRANSITIONS.get(complaint.status, [])
    if new_status not in allowed:
        raise ValueError(
            f"Cannot transition from '{complaint.status}' to '{new_status}'. "
            f"Allowed: {allowed}"
        )

    if new_status == "rejected":
        reason = (rejection_reason or "").strip()
        if not reason:
            raise ValueError("A rejection reason is required when rejecting a complaint.")
        complaint.rejection_reason = reason

    old_status = complaint.status
    complaint.status = new_status
    complaint.updated_at = datetime.now(timezone.utc)

    history = StatusHistory(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        old_status=old_status,
        new_status=new_status,
        changed_by_id=actor_id,
        note=note.strip() if note else None,
    )
    db.add(history)
    db.commit()
    db.refresh(complaint)
    return complaint


def assign_complaint(
    db: Session,
    complaint_id: str,
    department_id: str,
    officer_id: str | None,
    actor_id: str,
    note: str | None = None,
) -> Complaint:
    """Assign or reassign a complaint to a department and optionally an officer."""
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if complaint is None:
        raise ValueError("Complaint not found")

    department = db.query(Department).filter(Department.id == department_id).first()
    if department is None:
        raise ValueError("Department not found")

    if officer_id:
        officer = (
            db.query(User)
            .filter(User.id == officer_id, User.role == "officer", User.is_active.is_(True))
            .first()
        )
        if officer is None:
            raise ValueError("Officer not found or inactive")
        complaint.assigned_officer_id = officer_id
    else:
        complaint.assigned_officer_id = None

    complaint.assigned_department_id = department_id

    assignment = Assignment(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        department_id=department_id,
        officer_id=officer_id,
        assigned_by_id=actor_id,
        note=note.strip() if note else f"Assigned to {department.name}",
    )
    db.add(assignment)

    old_status = complaint.status
    if complaint.status in ("submitted", "reopened"):
        complaint.status = "assigned"
        history = StatusHistory(
            id=str(uuid.uuid4()),
            complaint_id=complaint.id,
            old_status=old_status,
            new_status="assigned",
            changed_by_id=actor_id,
            note=note.strip() if note else f"Assigned to {department.name}",
        )
        db.add(history)

    complaint.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(complaint)
    return complaint
