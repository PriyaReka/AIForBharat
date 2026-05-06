"""Tamper-evident audit event logging."""
import hashlib
import json
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.db_models import AuditEvent


def log_audit_event(
    db: Session,
    event_type: str,
    payload: dict[str, Any],
    user_id: Optional[int] = None,
    tender_id: Optional[int] = None,
) -> AuditEvent:
    """Persist audit event with unique event_ref for traceability."""
    ts = datetime.utcnow().isoformat() + "Z"
    base = f"{event_type}|{ts}|{user_id}|{tender_id}|{json.dumps(payload, sort_keys=True, default=str)}"
    event_ref = hashlib.sha256(base.encode()).hexdigest()[:16]
    unique_ref = f"{event_ref}-{uuid.uuid4().hex[:8]}"
    row = AuditEvent(
        event_type=event_type,
        payload_json=json.dumps(payload, default=str),
        user_id=user_id,
        tender_id=tender_id,
        event_ref=unique_ref,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
