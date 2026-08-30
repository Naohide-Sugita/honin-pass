"""デモ専用：Mock PF による本人確認の完了。

開発環境（APP_ENV=local）でのみ有効。本番ビルドでは 404。
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.providers import get_provider
from app.schemas.verification import MockComplete, VerificationView
from app.seed import seed as run_seed
from app.services import verification_service
from app.services.errors import VerificationNotFound

router = APIRouter(prefix="/api/v1/mock", tags=["mock"])


def _guard_mock_enabled() -> None:
    if not get_settings().enable_mock_pf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)


@router.post("/seed")
def seed_demo_data(db: Session = Depends(get_db)) -> dict:
    """デモ用 merchant / store を用意して ID を返す（結合テストの起点。production では無効）。"""
    _guard_mock_enabled()
    return run_seed(db)


@router.post(
    "/pf/verifications/{verification_id}/complete",
    response_model=VerificationView,
)
def complete_mock_verification(
    verification_id: uuid.UUID,
    payload: MockComplete,
    db: Session = Depends(get_db),
) -> VerificationView:
    _guard_mock_enabled()
    try:
        verification = verification_service.get_verification(db, verification_id)
    except VerificationNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="verification not found"
        ) from exc

    adapter = get_provider(verification.provider)
    raw = {
        "external_verification_id": verification.external_verification_id,
        "result": payload.result,
        "subject_id": payload.subject_id,
        "verified_attributes": payload.verified_attributes,
        "reason_code": payload.reason_code,
    }
    result = adapter.normalize_callback(raw)
    verification = verification_service.apply_provider_result(db, verification, result)

    return VerificationView(
        verification_id=verification.id,
        status=verification.status,
        session_status=verification.session.status,
    )
