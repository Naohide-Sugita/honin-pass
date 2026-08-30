"""登録セッションの業務ロジック。"""

import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RegistrationSession, Store
from app.models.enums import ActorType, AuditEventType, SessionStatus
from app.schemas.session import RegistrationSessionCreate
from app.services.audit import record_event
from app.services.errors import SessionConflict, SessionExpired, SessionNotFound, StoreNotFound

# 期限切れ扱いにできる（＝まだ本人確認へ進んでいない）状態
_PRE_VERIFICATION_STATUSES = {SessionStatus.CREATED, SessionStatus.OPENED}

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


def load_by_token(db: Session, public_token: str) -> RegistrationSession:
    """public_token でセッションを引く。無ければ SessionNotFound。"""
    session = db.scalar(
        select(RegistrationSession).where(
            RegistrationSession.public_token == public_token
        )
    )
    if session is None:
        raise SessionNotFound(public_token)
    return session


def expire_if_needed(db: Session, session: RegistrationSession) -> None:
    """CREATED / OPENED のまま期限切れなら EXPIRED へ遷移して SessionExpired を送出。"""
    status = SessionStatus(session.status)
    if status in _PRE_VERIFICATION_STATUSES and session.expires_at <= datetime.now(UTC):
        session.status = SessionStatus.EXPIRED
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.SESSION_EXPIRED,
            actor_type=ActorType.SYSTEM,
        )
        db.commit()
        raise SessionExpired(str(session.public_token))


def get_public_session(db: Session, public_token: str) -> RegistrationSession:
    """ユーザーが QR から開いたときのセッション取得。

    - 見つからなければ SessionNotFound
    - 期限切れなら EXPIRED へ遷移して SessionExpired
    - 完了済み・取消済みなど再利用不可なら SessionConflict
    - CREATED なら OPENED へ遷移し SESSION_OPENED を記録（QR 読取に相当）
    """
    session = load_by_token(db, public_token)
    expire_if_needed(db, session)

    status = SessionStatus(session.status)
    if status is SessionStatus.EXPIRED:
        raise SessionExpired(public_token)
    if status in {SessionStatus.CANCELLED, SessionStatus.COMPLETED}:
        raise SessionConflict(f"session is {status}: {public_token}")

    if status is SessionStatus.CREATED:
        session.status = SessionStatus.OPENED
        session.opened_at = datetime.now(UTC)
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.SESSION_OPENED,
            actor_type=ActorType.USER,
        )
        db.commit()
        db.refresh(session)

    return session


def get_session_by_id(db: Session, session_id: object) -> RegistrationSession:
    session = db.get(RegistrationSession, session_id)
    if session is None:
        raise SessionNotFound(session_id)
    return session
