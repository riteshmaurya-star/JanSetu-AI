from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=500)
    description: str = Field(..., min_length=5, max_length=5000)
    category: Optional[str] = None
    location_text: Optional[str] = Field(default=None, max_length=500)
    location_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    location_lng: Optional[float] = Field(default=None, ge=-180, le=180)


class AIAssessmentResponse(BaseModel):
    suggested_category: str
    confidence: float
    model_version: str
    manual_review_required: bool
    suggested_priority: str

    model_config = {"from_attributes": True}


class StatusHistoryResponse(BaseModel):
    id: str
    old_status: Optional[str] = None
    new_status: str
    changed_by_id: str
    changed_by_name: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AttachmentResponse(BaseModel):
    id: str
    original_filename: str
    content_type: str
    file_size: int
    created_at: datetime

    model_config = {"from_attributes": True}


class FeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=2000)


class FeedbackResponse(BaseModel):
    id: str
    rating: int
    comment: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ComplaintResponse(BaseModel):
    id: str
    reference_id: str
    citizen_id: str
    citizen_name: Optional[str] = None
    title: str
    description: str
    category: Optional[str] = None
    priority: str
    status: str
    location_text: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    assigned_department_id: Optional[str] = None
    assigned_department_name: Optional[str] = None
    assigned_officer_id: Optional[str] = None
    assigned_officer_name: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    ai_assessment: Optional[AIAssessmentResponse] = None
    status_history: list[StatusHistoryResponse] = []
    attachments: list[AttachmentResponse] = []
    feedbacks: list[FeedbackResponse] = []

    model_config = {"from_attributes": True}


class ComplaintListResponse(BaseModel):
    id: str
    reference_id: str
    title: str
    category: Optional[str] = None
    priority: str
    status: str
    location_text: Optional[str] = None
    citizen_id: str
    citizen_name: Optional[str] = None
    assigned_department_id: Optional[str] = None
    assigned_department_name: Optional[str] = None
    assigned_officer_id: Optional[str] = None
    assigned_officer_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ComplaintSummaryResponse(BaseModel):
    total: int = 0
    pending: int = 0
    in_progress: int = 0
    resolved: int = 0


class StatusUpdateRequest(BaseModel):
    status: str
    note: Optional[str] = Field(default=None, max_length=2000)
    rejection_reason: Optional[str] = Field(default=None, max_length=2000)


class AssignRequest(BaseModel):
    department_id: str
    officer_id: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=1000)
