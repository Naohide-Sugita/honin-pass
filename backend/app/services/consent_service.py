"""同意の業務ロジック。

- 同意時点の目的・提供先を snapshot 保存（後からマスタが変わっても残す）
- accepted=false は個人情報を取得せず CANCELLED
- accepted=true は要求属性の範囲内のみ受け付け、CONSENTED へ遷移
"""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import Consent, ConsentAttribute, RegistrationSession
from app.models.enums import ActorType, AuditEventType, SessionStatus
from app.schemas.consent import ConsentCreate
from app.services import session_service
from app.services.audit import record_event
from app.services.errors import ConsentInvalid, SessionConflict


def submit_consent(
    db: Session, public_token: str, payload: ConsentCreate
) -> RegistrationSession:
    session = session_service.load_by_token(db, public_token)
    session_service.expire_if_needed(db, session)

    status = SessionStatus(session.status)
    if session.consent is not None or status is SessionStatus.CONSENTED:
        raise SessionConflict("consent already submitted")
    if status is not SessionStatus.OPENED:
        raise SessionConflict(f"session is {status}, expected OPENED")

    now = datetime.now(UTC)

    if not payload.accepted:
        session.status = SessionStatus.CANCELLED
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.CONSENT_REJECTED,
            actor_type=ActorType.USER,
        )
        db.commit()
        db.refresh(session)
        return session

    # 重複を除いた同意属性
    attributes = list(dict.fromkeys(str(code) for code in payload.attributes))
    required = set(session.required_attributes)
    if not attributes:
        raise ConsentInvalid("at least one attribute is required to accept")
    if not set(attributes).issubset(required):
        raise ConsentInvalid("consented attributes must be within required_attributes")

    consent = Consent(
        session_id=session.id,
        accepted=True,
        consented_at=now,
        purpose_snapshot=session.purpose,
        recipient_snapshot=session.store.merchant.name,
    )
    db.add(consent)
    db.flush()
    for code in attributes:
        db.add(ConsentAttribute(consent_id=consent.id, attribute_code=code))

    session.status = SessionStatus.CONSENTED
    record_event(
        db,
        session_id=session.id,
        event_type=AuditEventType.CONSENT_ACCEPTED,
        actor_type=ActorType.USER,
        provided_attributes={"attributes": attributes},
    )
    db.commit()
    db.refresh(session)
    return session
