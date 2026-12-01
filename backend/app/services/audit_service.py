from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.audit_event import AuditEvent


def log_audit(
    db: Session,
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict | str | None = None,
    ip_address: str | None = None,
) -> AuditEvent:
    """Create an audit log entry."""
    if isinstance(details, dict):
        details_str = json.dumps(details)
    else:
        details_str = details

    event = AuditEvent(
        id=str(uuid.uuid4()),
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details_str,
        ip_address=ip_address,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event
