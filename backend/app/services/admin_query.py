"""管理画面向けの読み取りクエリ。参照のみ、業務状態は変更しない。"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import AuditLog, Member, Merchant, RegistrationSession, Store
from app.models.enums import AuditEventType
from app.schemas.admin import (
    AuditLogItem,
    ConsentDetail,
    MemberDetail,
    MemberListItem,
    SessionDetail,
    SessionListItem,
    VerificationDetail,
)
from app.services.errors import SessionNotFound


def _completed_audit(session: RegistrationSession) -> AuditLog | None:
    for log in session.audit_logs:
        if log.event_type == AuditEventType.REGISTRATION_COMPLETED:
            return log
    return None


def _verification_method(session: RegistrationSession) -> str | None:
    log = _completed_audit(session)
    if log and log.log_metadata:
        return log.log_metadata.get("verification_method")
    return None


def _provided_to_company(session: RegistrationSession) -> list[str]:
    log = _completed_audit(session)
    if log and log.provided_attributes:
        return list(log.provided_attributes.get("attributes", []))
    return []


def _list_item(session: RegistrationSession) -> SessionListItem:
    store = session.store
    return SessionListItem(
        session_id=session.id,
        created_at=session.created_at,
        merchant_name=store.merchant.name,
        store_name=store.name,
        purpose=session.purpose,
        status=session.status,
        verification_status=(
            session.verification.status if session.verification else None
        ),
        verification_method=_verification_method(session),
        member_id=session.member.id if session.member else None,
    )


def _load_session(db: Session, session_id: uuid.UUID) -> RegistrationSession:
    session = db.scalar(
        select(RegistrationSession)
        .where(RegistrationSession.id == session_id)
        .options(
            selectinload(RegistrationSession.store).selectinload(Store.merchant),
            selectinload(RegistrationSession.consent),
            selectinload(RegistrationSession.verification),
            selectinload(RegistrationSession.member),
            selectinload(RegistrationSession.audit_logs),
        )
    )
    if session is None:
        raise SessionNotFound(session_id)
    return session


def list_sessions(db: Session, *, limit: int, offset: int) -> list[SessionListItem]:
    sessions = db.scalars(
        select(RegistrationSession)
        .order_by(RegistrationSession.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [_list_item(s) for s in sessions]


def get_session_detail(db: Session, session_id: uuid.UUID) -> SessionDetail:
    session = _load_session(db, session_id)
    base = _list_item(session)

    consent = None
    if session.consent is not None:
        consent = ConsentDetail(
            accepted=session.consent.accepted,
            consented_at=session.consent.consented_at,
            purpose_snapshot=session.consent.purpose_snapshot,
            recipient_snapshot=session.consent.recipient_snapshot,
            attributes=sorted(a.attribute_code for a in session.consent.attributes),
        )

    verification = None
    if session.verification is not None:
        v = session.verification
        verification = VerificationDetail(
            provider=v.provider,
            status=v.status,
            subject_id=v.subject_id,
            verified_at=v.verified_at,
            failure_reason_code=v.failure_reason_code,
            verified_attribute_codes=sorted(
                a.attribute_code for a in v.attributes
            ),
        )

    member = None
    if session.member is not None:
        m = session.member
        member = MemberDetail(
            member_id=m.id,
            name=m.name,
            birth_date=m.birth_date,
            address=m.address,
            identity_verified=m.identity_verified,
            identity_verified_at=m.identity_verified_at,
        )

    audit_logs = [
        AuditLogItem(
            event_type=log.event_type,
            actor_type=log.actor_type,
            occurred_at=log.occurred_at,
            provider=log.provider,
            required_condition=log.required_condition,
            result=log.result,
            provided_attributes=log.provided_attributes,
            metadata=log.log_metadata,
        )
        for log in sorted(session.audit_logs, key=lambda x: x.occurred_at)
    ]

    return SessionDetail(
        **base.model_dump(),
        required_attributes=list(session.required_attributes),
        expires_at=session.expires_at,
        completed_at=session.completed_at,
        consent=consent,
        verification=verification,
        provided_to_company=_provided_to_company(session),
        member=member,
        audit_logs=audit_logs,
    )


def list_members(db: Session, *, limit: int, offset: int) -> list[MemberListItem]:
    rows = db.execute(
        select(Member, Merchant.name)
        .join(Merchant, Merchant.id == Member.merchant_id)
        .order_by(Member.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [
        MemberListItem(
            member_id=m.id,
            merchant_name=merchant_name,
            source_session_id=m.source_session_id,
            name=m.name,
            birth_date=m.birth_date,
            address=m.address,
            identity_verified=m.identity_verified,
            identity_verified_at=m.identity_verified_at,
            created_at=m.created_at,
        )
        for m, merchant_name in rows
    ]


def get_member(db: Session, member_id: uuid.UUID) -> MemberListItem:
    row = db.execute(
        select(Member, Merchant.name)
        .join(Merchant, Merchant.id == Member.merchant_id)
        .where(Member.id == member_id)
    ).first()
    if row is None:
        raise SessionNotFound(member_id)
    m, merchant_name = row
    return MemberListItem(
        member_id=m.id,
        merchant_name=merchant_name,
        source_session_id=m.source_session_id,
        name=m.name,
        birth_date=m.birth_date,
        address=m.address,
        identity_verified=m.identity_verified,
        identity_verified_at=m.identity_verified_at,
        created_at=m.created_at,
    )


def list_audit_logs(
    db: Session,
    *,
    session_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> list[AuditLogItem]:
    stmt = select(AuditLog).order_by(AuditLog.occurred_at.desc())
    if session_id is not None:
        stmt = stmt.where(AuditLog.session_id == session_id)
    logs = db.scalars(stmt.limit(limit).offset(offset)).all()
    return [
        AuditLogItem(
            event_type=log.event_type,
            actor_type=log.actor_type,
            occurred_at=log.occurred_at,
            provider=log.provider,
            required_condition=log.required_condition,
            result=log.result,
            provided_attributes=log.provided_attributes,
            metadata=log.log_metadata,
        )
        for log in logs
    ]
