"""本番 PF Adapter を想定した callback 境界。

MVP では Mock 完了 API から実質同じ処理を通すが、実 PF の HTTP callback を
受ける口として最小の形を用意しておく（署名検証 / shared secret / mTLS 等は将来）。
"""

from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.providers import get_provider
from app.schemas.verification import VerificationView
from app.services import verification_service
from app.services.errors import VerificationNotFound

router = APIRouter(prefix="/api/v1", tags=["callbacks"])


@router.post("/provider-callbacks/{provider}", response_model=VerificationView)
def provider_callback(
    provider: str,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
) -> VerificationView:
    try:
        adapter = get_provider(provider)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc

    try:
        result = adapter.normalize_callback(payload)
        verification = verification_service.get_by_external_id(
            db, result.external_verification_id
        )
    except (KeyError, VerificationNotFound) as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="verification not found"
        ) from exc

    verification = verification_service.apply_provider_result(db, verification, result)
    return VerificationView(
        verification_id=verification.id,
        status=verification.status,
        session_status=verification.session.status,
    )
