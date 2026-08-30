"""監査ログの記録ヘルパ。

業務データの更新と同じセッション（トランザクション）内で `db.add` する。
commit は呼び出し側に任せる。
"""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditLog


def record_event(
    db: Session,
    *,
    session_id: uuid.UUID,
    event_type: str,
    actor_type: str,
    provider: str | None = None,
    required_condition: str | None = None,
    result: str | None = None,
    provided_attributes: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    log = AuditLog(
        session_id=session_id,
        event_type=str(event_type),
        actor_type=str(actor_type),
        occurred_at=datetime.now(UTC),
        provider=provider,
        required_condition=required_condition,
        result=result,
        provided_attributes=provided_attributes,
        log_metadata=metadata,
    )
    db.add(log)
    return log
