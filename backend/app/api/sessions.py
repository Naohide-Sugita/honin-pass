"""店舗管理向け：登録セッション。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.schemas.session import RegistrationSessionCreate, RegistrationSessionCreated
from app.services import session_service
from app.services.errors import StoreNotFound

router = APIRouter(prefix="/api/v1", tags=["sessions"])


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

    settings = get_settings()
    return RegistrationSessionCreated(
        session_id=session.id,
        public_token=session.public_token,
        registration_url=f"{settings.public_base_url}/r/{session.public_token}",
        status=session.status,
        expires_at=session.expires_at,
    )
