import json
from typing import Any

from sqlalchemy.orm import Session

from .. import models


def write_audit_log(
    db: Session,
    *,
    user_id: int | None,
    action: str,
    entity: str,
    entity_id: int | None = None,
    order_id: int | None = None,
    details: dict[str, Any] | None = None,
) -> models.AuditLog:
    entry = models.AuditLog(
        user_id=user_id,
        order_id=order_id,
        action=action,
        entity=entity,
        entity_id=entity_id,
        details=json.dumps(details or {}, ensure_ascii=False),
    )
    db.add(entry)
    return entry
