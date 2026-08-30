"""本人確認の業務ロジック。

- start_verification: CONSENTED → VERIFYING、identity_verification を作成
- apply_provider_result: PF から正規化済み結果を受け、VERIFIED / VERIFICATION_FAILED へ
  （同じ結果を複数回受けても状態が変わらないよう冪等にする）
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import IdentityVerification, RegistrationSession, VerifiedAttribute
from app.models.enums import (
    ActorType,
    AuditEventType,
    SessionStatus,
    VerificationStatus,
)
from app.providers import VerificationResult, get_provider
from app.services import session_service
from app.services.audit import record_event
from app.services.errors import SessionConflict, VerificationNotFound

_TERMINAL_VERIFICATION = {VerificationStatus.VERIFIED, VerificationStatus.FAILED}


def start_verification(db: Session, public_token: str) -> IdentityVerification:
    session = session_service.load_by_token(db, public_token)
    session_service.expire_if_needed(db, session)

    if SessionStatus(session.status) is not SessionStatus.CONSENTED:
        raise SessionConflict(
            f"session is {session.status}, expected CONSENTED"
        )
    if session.verification is not None:
        raise SessionConflict("verification already started")

    adapter = get_provider()
    consented = (
        [a.attribute_code for a in session.consent.attributes]
        if session.consent
        else []
    )
    external_id = adapter.start_verification(
        session_id=str(session.id), consented_attributes=consented
    )

    verification = IdentityVerification(
        session_id=session.id,
        provider=adapter.name,
        external_verification_id=external_id,
        status=VerificationStatus.PENDING,
    )
    db.add(verification)
    session.status = SessionStatus.VERIFYING
    record_event(
        db,
        session_id=session.id,
        event_type=AuditEventType.VERIFICATION_STARTED,
        actor_type=ActorType.USER,
        provider=adapter.name,
    )
    db.commit()
    db.refresh(verification)
    return verification


def get_verification(db: Session, verification_id: object) -> IdentityVerification:
    verification = db.get(IdentityVerification, verification_id)
    if verification is None:
        raise VerificationNotFound(verification_id)
    return verification


def get_by_external_id(db: Session, external_id: str) -> IdentityVerification:
    verification = db.scalar(
        select(IdentityVerification).where(
            IdentityVerification.external_verification_id == external_id
        )
    )
    if verification is None:
        raise VerificationNotFound(external_id)
    return verification


def apply_provider_result(
    db: Session,
    verification: IdentityVerification,
    result: VerificationResult,
) -> IdentityVerification:
    """正規化済みの PF 結果を反映する。

    冪等性：verification が既に VERIFIED / FAILED なら、何もせず現状を返す。
    """
    if VerificationStatus(verification.status) in _TERMINAL_VERIFICATION:
        return verification

    session: RegistrationSession = verification.session
    now = datetime.now(UTC)

    if result.status == "VERIFIED":
        verification.status = VerificationStatus.VERIFIED
        verification.subject_id = result.subject_id
        verification.verified_at = result.verified_at or now
        for code, value in result.verified_attributes.items():
            db.add(
                VerifiedAttribute(
                    verification_id=verification.id,
                    attribute_code=code,
                    attribute_value=value,
                    verified_at=verification.verified_at,
                )
            )
        session.status = SessionStatus.VERIFIED
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.VERIFICATION_SUCCEEDED,
            actor_type=ActorType.PROVIDER,
            provider=result.provider,
        )
    else:
        verification.status = VerificationStatus.FAILED
        verification.failure_reason_code = result.failure_reason_code
        session.status = SessionStatus.VERIFICATION_FAILED
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.VERIFICATION_FAILED,
            actor_type=ActorType.PROVIDER,
            provider=result.provider,
            result=result.failure_reason_code,
        )

    db.commit()
    db.refresh(verification)
    return verification
