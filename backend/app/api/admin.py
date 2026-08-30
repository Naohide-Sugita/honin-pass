"""店舗・企業向け管理 API（参照のみ）。

`local` / `production` は X-Admin-Key 必須。公開デモ（`APP_ENV=demo`）は
合成データのみのため、閲覧者がキー無しで参照できる（`require_admin_read`）。
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.admin_auth import require_admin_read
from app.api.deps import get_db
from app.schemas.admin import (
    AuditLogItem,
    MemberListItem,
    SessionDetail,
    SessionListItem,
)
from app.services import admin_query
from app.services.errors import SessionNotFound

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin_read)],
)


@router.get("/registration-sessions", response_model=list[SessionListItem])
def list_registration_sessions(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[SessionListItem]:
    return admin_query.list_sessions(db, limit=limit, offset=offset)


@router.get("/registration-sessions/{session_id}", response_model=SessionDetail)
def get_registration_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> SessionDetail:
    try:
        return admin_query.get_session_detail(db, session_id)
    except SessionNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="session not found"
        ) from exc


@router.get("/members", response_model=list[MemberListItem])
def list_members(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[MemberListItem]:
    return admin_query.list_members(db, limit=limit, offset=offset)


@router.get("/members/{member_id}", response_model=MemberListItem)
def get_member(
    member_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> MemberListItem:
    try:
        return admin_query.get_member(db, member_id)
    except SessionNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="member not found"
        ) from exc


@router.get("/audit-logs", response_model=list[AuditLogItem])
def list_audit_logs(
    session_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[AuditLogItem]:
    return admin_query.list_audit_logs(
        db, session_id=session_id, limit=limit, offset=offset
    )
