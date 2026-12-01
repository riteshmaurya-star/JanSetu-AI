from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.middleware.rate_limit import _get_client_ip
from app.models.attachment import Attachment
from app.models.complaint import Complaint
from app.models.feedback import Feedback
from app.models.officer_profile import OfficerProfile
from app.models.user import User
from app.schemas.complaint import (
    AIAssessmentResponse,
    AssignRequest,
    AttachmentResponse,
    ComplaintCreate,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintSummaryResponse,
    FeedbackCreate,
    FeedbackResponse,
    StatusHistoryResponse,
    StatusUpdateRequest,
)
from app.services.audit_service import log_audit
from app.services.complaint_service import (
    assign_complaint,
    create_complaint,
    get_all_complaints,
    get_complaint_detail,
    get_complaints_for_citizen,
    get_complaints_for_officer,
    update_status,
    user_can_access_complaint,
)

router = APIRouter(prefix="/api/v1/complaints", tags=["complaints"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _get_upload_dir() -> Path:
    base = Path(__file__).resolve().parents[3]
    upload_dir = Path(settings.UPLOAD_DIR)
    if not upload_dir.is_absolute():
        upload_dir = base / upload_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir.resolve()


def _detect_image_magic(data: bytes) -> str | None:
    """Validate actual image file magic bytes (JPEG, PNG, WebP)."""
    if len(data) >= 3 and data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _validate_and_save_upload(upload_file: UploadFile) -> tuple[str, str, str, int]:
    """Validate file extension, MIME type, magic bytes, and size, then store safely."""
    original_name = os.path.basename(upload_file.filename or "upload")
    ext = Path(original_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file extension. Only JPEG, PNG, and WebP images are allowed.",
        )

    content_type = (upload_file.content_type or "").lower()
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file MIME type. Only JPEG, PNG, and WebP images are allowed.",
        )

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = upload_file.file.read(max_bytes + 1)
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB.",
        )

    detected_mime = _detect_image_magic(content)
    if detected_mime is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match a valid JPEG, PNG, or WebP image signature.",
        )

    expected_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    if expected_map[ext] != detected_mime or content_type != detected_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File extension or MIME type does not match actual image content.",
        )

    stored_name = f"{uuid.uuid4()}{ext}"
    upload_dir = _get_upload_dir()
    dest = (upload_dir / stored_name).resolve()
    if not str(dest).startswith(str(upload_dir)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")

    with open(dest, "wb") as f:
        f.write(content)

    return original_name, stored_name, detected_mime, len(content)


def _serialize_list_item(c: Complaint) -> ComplaintListResponse:
    return ComplaintListResponse(
        id=c.id,
        reference_id=c.reference_id,
        title=c.title,
        category=c.category,
        priority=c.priority,
        status=c.status,
        location_text=c.location_text,
        citizen_id=c.citizen_id,
        citizen_name=c.citizen.display_name if c.citizen else None,
        assigned_department_id=c.assigned_department_id,
        assigned_department_name=c.assigned_department.name if c.assigned_department else None,
        assigned_officer_id=c.assigned_officer_id,
        assigned_officer_name=c.assigned_officer.display_name if c.assigned_officer else None,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def _serialize_detail(c: Complaint) -> ComplaintResponse:
    latest_ai = c.ai_assessments[0] if c.ai_assessments else None
    return ComplaintResponse(
        id=c.id,
        reference_id=c.reference_id,
        citizen_id=c.citizen_id,
        citizen_name=c.citizen.display_name if c.citizen else None,
        title=c.title,
        description=c.description,
        category=c.category,
        priority=c.priority,
        status=c.status,
        location_text=c.location_text,
        location_lat=c.location_lat,
        location_lng=c.location_lng,
        assigned_department_id=c.assigned_department_id,
        assigned_department_name=c.assigned_department.name if c.assigned_department else None,
        assigned_officer_id=c.assigned_officer_id,
        assigned_officer_name=c.assigned_officer.display_name if c.assigned_officer else None,
        rejection_reason=c.rejection_reason,
        created_at=c.created_at,
        updated_at=c.updated_at,
        ai_assessment=AIAssessmentResponse.model_validate(latest_ai) if latest_ai else None,
        status_history=[
            StatusHistoryResponse(
                id=h.id,
                old_status=h.old_status,
                new_status=h.new_status,
                changed_by_id=h.changed_by_id,
                changed_by_name=h.changed_by.display_name if h.changed_by else None,
                note=h.note,
                created_at=h.created_at,
            )
            for h in c.status_history
        ],
        attachments=[AttachmentResponse.model_validate(a) for a in c.attachments],
        feedbacks=[FeedbackResponse.model_validate(fb) for fb in c.feedbacks],
    )


@router.post("/", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def submit_complaint(
    request: Request,
    title: str = Form(...),
    description: str = Form(...),
    category: Optional[str] = Form(None),
    location_text: Optional[str] = Form(None),
    location_lat: Optional[float] = Form(None),
    location_lng: Optional[float] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(require_role(["citizen"])),
    db: Session = Depends(get_db),
):
    """Create a complaint (citizen only), run AI assessment, and save optional image evidence."""
    try:
        payload = ComplaintCreate(
            title=title,
            description=description,
            category=category or None,
            location_text=location_text or None,
            location_lat=location_lat,
            location_lng=location_lng,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid complaint fields: {exc}",
        )

    saved_file_meta = None
    if file and file.filename:
        saved_file_meta = _validate_and_save_upload(file)

    complaint = create_complaint(db=db, citizen_id=current_user.id, data=payload)

    if saved_file_meta:
        orig_name, stored_name, mime_type, size_bytes = saved_file_meta
        att = Attachment(
            id=str(uuid.uuid4()),
            complaint_id=complaint.id,
            original_filename=orig_name,
            stored_filename=stored_name,
            content_type=mime_type,
            file_size=size_bytes,
            uploaded_by_id=current_user.id,
        )
        db.add(att)
        db.commit()
        db.refresh(complaint)

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="complaint_created",
        resource_type="complaint",
        resource_id=complaint.id,
        details={"reference_id": complaint.reference_id, "category": complaint.category},
        ip_address=_get_client_ip(request),
    )
    return _serialize_detail(complaint)


@router.get("/summary", response_model=ComplaintSummaryResponse)
def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Live summary counts (Total, Pending, In Progress, Resolved) for current user's scope."""
    if current_user.role == "citizen":
        complaints = get_complaints_for_citizen(db, current_user.id, skip=0, limit=1000)
    elif current_user.role == "officer":
        profile = db.query(OfficerProfile).filter(OfficerProfile.user_id == current_user.id).first()
        dept_id = profile.department_id if profile else None
        complaints = get_complaints_for_officer(db, current_user.id, dept_id, skip=0, limit=1000)
    else:
        complaints = get_all_complaints(db, skip=0, limit=5000)

    total = len(complaints)
    pending = sum(1 for c in complaints if c.status in {"submitted", "assigned", "reopened"})
    in_progress = sum(1 for c in complaints if c.status in {"under_review", "in_progress"})
    resolved = sum(1 for c in complaints if c.status == "resolved")

    return ComplaintSummaryResponse(
        total=total,
        pending=pending,
        in_progress=in_progress,
        resolved=resolved,
    )


@router.get("/", response_model=list[ComplaintListResponse])
def list_complaints(
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List complaints filtered strictly by authenticated user's role."""
    if current_user.role == "citizen":
        rows = get_complaints_for_citizen(
            db, current_user.id, skip=skip, limit=limit, status_filter=status_filter, search=search
        )
    elif current_user.role == "officer":
        profile = db.query(OfficerProfile).filter(OfficerProfile.user_id == current_user.id).first()
        dept_id = profile.department_id if profile else None
        rows = get_complaints_for_officer(
            db,
            current_user.id,
            dept_id,
            skip=skip,
            limit=limit,
            status_filter=status_filter,
            priority_filter=priority,
            search=search,
        )
    else:
        rows = get_all_complaints(
            db,
            skip=skip,
            limit=limit,
            status_filter=status_filter,
            priority_filter=priority,
            search=search,
        )

    return [_serialize_list_item(c) for c in rows]


@router.get("/{complaint_id}", response_model=ComplaintResponse)
def get_complaint(
    complaint_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get complaint detail with strict IDOR/RBAC verification."""
    complaint = get_complaint_detail(db, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if not user_can_access_complaint(db, current_user, complaint):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return _serialize_detail(complaint)


@router.patch("/{complaint_id}/status", response_model=ComplaintResponse)
def patch_complaint_status(
    complaint_id: str,
    payload: StatusUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update complaint status via valid state transitions."""
    complaint = get_complaint_detail(db, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if not user_can_access_complaint(db, current_user, complaint):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Citizens may ONLY reopen their own resolved complaint
    if current_user.role == "citizen":
        if not (complaint.status == "resolved" and payload.status == "reopened"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Citizens can only reopen a resolved complaint.",
            )

    try:
        updated = update_status(
            db=db,
            complaint_id=complaint_id,
            actor_id=current_user.id,
            new_status=payload.status,
            note=payload.note,
            rejection_reason=payload.rejection_reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="complaint_status_updated",
        resource_type="complaint",
        resource_id=updated.id,
        details={"new_status": updated.status},
        ip_address=_get_client_ip(request),
    )
    return _serialize_detail(updated)


@router.post("/{complaint_id}/assign", response_model=ComplaintResponse)
def assign_complaint_endpoint(
    complaint_id: str,
    payload: AssignRequest,
    request: Request,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db),
):
    """Assign/reassign a complaint to a department and optionally an officer (admin only)."""
    try:
        updated = assign_complaint(
            db=db,
            complaint_id=complaint_id,
            department_id=payload.department_id,
            officer_id=payload.officer_id,
            actor_id=current_user.id,
            note=payload.note,
        )
    except ValueError as exc:
        detail = str(exc)
        code = status.HTTP_404_NOT_FOUND if "not found" in detail.lower() else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=detail)

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="complaint_assigned",
        resource_type="complaint",
        resource_id=updated.id,
        details={"department_id": payload.department_id, "officer_id": payload.officer_id},
        ip_address=_get_client_ip(request),
    )
    return _serialize_detail(updated)


@router.post("/{complaint_id}/attachments", response_model=AttachmentResponse, status_code=status.HTTP_201_CREATED)
def upload_attachment(
    complaint_id: str,
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload validated image evidence to an accessible complaint."""
    complaint = get_complaint_detail(db, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if not user_can_access_complaint(db, current_user, complaint):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    orig_name, stored_name, mime_type, size_bytes = _validate_and_save_upload(file)
    att = Attachment(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        original_filename=orig_name,
        stored_filename=stored_name,
        content_type=mime_type,
        file_size=size_bytes,
        uploaded_by_id=current_user.id,
    )
    db.add(att)
    db.commit()
    db.refresh(att)

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="attachment_uploaded",
        resource_type="attachment",
        resource_id=att.id,
        details={"complaint_id": complaint.id, "file_size": size_bytes},
        ip_address=_get_client_ip(request),
    )
    return att


@router.get("/{complaint_id}/attachments/{attachment_id}")
def download_attachment(
    complaint_id: str,
    attachment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Serve private attachment strictly after auth + IDOR authorization checks."""
    complaint = get_complaint_detail(db, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if not user_can_access_complaint(db, current_user, complaint):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    att = (
        db.query(Attachment)
        .filter(Attachment.id == attachment_id, Attachment.complaint_id == complaint_id)
        .first()
    )
    if att is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")

    upload_dir = _get_upload_dir()
    file_path = (upload_dir / att.stored_filename).resolve()
    if not str(file_path).startswith(str(upload_dir)) or not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment file missing")

    return FileResponse(
        path=str(file_path),
        media_type=att.content_type,
        filename=att.original_filename,
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.post("/{complaint_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    complaint_id: str,
    payload: FeedbackCreate,
    request: Request,
    current_user: User = Depends(require_role(["citizen"])),
    db: Session = Depends(get_db),
):
    """Submit citizen feedback for a resolved complaint owned by the citizen."""
    complaint = get_complaint_detail(db, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    if complaint.citizen_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if complaint.status != "resolved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback can only be submitted once a complaint is resolved.",
        )

    existing = db.query(Feedback).filter(Feedback.complaint_id == complaint.id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Feedback has already been submitted for this complaint.",
        )

    fb = Feedback(
        id=str(uuid.uuid4()),
        complaint_id=complaint.id,
        citizen_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment.strip() if payload.comment else None,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    log_audit(
        db=db,
        actor_id=current_user.id,
        action="feedback_submitted",
        resource_type="feedback",
        resource_id=fb.id,
        details={"complaint_id": complaint.id, "rating": fb.rating},
        ip_address=_get_client_ip(request),
    )
    return fb
