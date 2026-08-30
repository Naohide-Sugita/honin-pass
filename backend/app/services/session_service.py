"""登録セッションの業務ロジック。"""

import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.models import RegistrationSession, Store
from app.models.enums import ActorType, AuditEventType, SessionStatus
from app.schemas.session import RegistrationSessionCreate
from app.services.audit import record_event
from app.services.errors import StoreNotFound

# public_token の推測困難さ。token_urlsafe(32) で約 43 文字。
_TOKEN_BYTES = 32


def create_session(
    db: Session, payload: RegistrationSessionCreate
) -> RegistrationSession:
    """登録セッションを作成し、SESSION_CREATED を監査ログへ残す。

    - store が存在しなければ StoreNotFound
    - public_token は推測困難なランダム値
    - 個人情報は一切保存しない
    """
    store = db.get(Store, payload.store_id)
    if store is None:
        raise StoreNotFound(payload.store_id)

    now = datetime.now(UTC)
    session = RegistrationSession(
        public_token=secrets.token_urlsafe(_TOKEN_BYTES),
        store_id=store.id,
        purpose=payload.purpose,
        required_attributes=[str(code) for code in payload.required_attributes],
        status=SessionStatus.CREATED,
        expires_at=now + timedelta(seconds=payload.expires_in_seconds),
    )
    db.add(session)
    db.flush()  # session.id を採番

    record_event(
        db,
        session_id=session.id,
        event_type=AuditEventType.SESSION_CREATED,
        actor_type=ActorType.STORE,
    )

    db.commit()
    db.refresh(session)
    return session
