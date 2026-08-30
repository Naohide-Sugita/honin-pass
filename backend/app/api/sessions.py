"""店舗管理向け：登録セッションと QR。"""

import io
import uuid

import segno
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.schemas.session import RegistrationSessionCreate, RegistrationSessionCreated
from app.services import session_service
from app.services.errors import SessionNotFound, StoreNotFound

router = APIRouter(prefix="/api/v1", tags=["sessions"])


def _registration_url(public_token: str) -> str:
    return f"{get_settings().public_base_url}/r/{public_token}"


@router.post(
    "/registration-sessions",
    response_model=RegistrationSessionCreated,
    status_code=status.HTTP_201_CREATED,
)
def create_registration_session(
    payload: RegistrationSessionCreate,
    db: Session = Depends(get_db),
) -> RegistrationSessionCreated:
    try:
        session = session_service.create_session(db, payload)
    except StoreNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc

    return RegistrationSessionCreated(
        session_id=session.id,
        public_token=session.public_token,
        registration_url=_registration_url(session.public_token),
        status=session.status,
        expires_at=session.expires_at,
    )


@router.get(
    "/registration-sessions/{session_id}/qr",
    responses={200: {"content": {"image/png": {}}}},
    response_class=Response,
)
def get_registration_session_qr(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Response:
    """登録 URL のみをエンコードした QR（PNG）。個人情報は載せない。"""
    try:
        session = session_service.get_session_by_id(db, session_id)
    except SessionNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="session not found"
        ) from exc

    buffer = io.BytesIO()
    segno.make(_registration_url(session.public_token), error="m").save(
        buffer, kind="png", scale=6, border=2
    )
    return Response(content=buffer.getvalue(), media_type="image/png")
