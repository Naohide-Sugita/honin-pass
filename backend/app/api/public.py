"""公開（ユーザー向け）：QR から開くセッション。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.session import PublicSession
from app.services import session_service
from app.services.errors import SessionConflict, SessionExpired, SessionNotFound

router = APIRouter(prefix="/api/v1/public", tags=["public"])


@router.get(
    "/registration-sessions/{public_token}",
    response_model=PublicSession,
)
def get_public_registration_session(
    public_token: str,
    db: Session = Depends(get_db),
) -> PublicSession:
    try:
        session = session_service.get_public_session(db, public_token)
    except SessionNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="session not found"
        ) from exc
    except SessionExpired as exc:
        raise HTTPException(
            status_code=status.HTTP_410_GONE, detail="このQRは期限切れです"
        ) from exc
    except SessionConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="このQRは使用できません"
        ) from exc

    store = session.store
    return PublicSession(
        merchant_name=store.merchant.name,
        store_name=store.name,
        purpose=session.purpose,
        required_attributes=list(session.required_attributes),
        status=session.status,
        expires_at=session.expires_at,
    )
