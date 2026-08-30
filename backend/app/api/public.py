"""公開（ユーザー向け）：QR から開くセッションと同意。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.consent import ConsentCreate, ConsentResult
from app.schemas.session import PublicMember, PublicSession
from app.schemas.verification import VerificationStarted
from app.services import consent_service, session_service, verification_service
from app.services.errors import (
    ConsentInvalid,
    SessionConflict,
    SessionExpired,
    SessionNotFound,
)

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
        result=session_service.public_result(db, session),
    )


@router.post(
    "/registration-sessions/{public_token}/consents",
    response_model=ConsentResult,
    status_code=status.HTTP_201_CREATED,
)
def submit_consent(
    public_token: str,
    payload: ConsentCreate,
    db: Session = Depends(get_db),
) -> ConsentResult:
    try:
        session = consent_service.submit_consent(db, public_token, payload)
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
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except ConsentInvalid as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    consented = [a.attribute_code for a in session.consent.attributes] if session.consent else []
    return ConsentResult(
        session_status=session.status,
        accepted=payload.accepted,
        attributes=consented,
    )


@router.post(
    "/registration-sessions/{public_token}/verifications",
    response_model=VerificationStarted,
    status_code=status.HTTP_201_CREATED,
)
def start_verification(
    public_token: str,
    db: Session = Depends(get_db),
) -> VerificationStarted:
    try:
        verification = verification_service.start_verification(db, public_token)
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
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    return VerificationStarted(
        verification_id=verification.id,
        provider=verification.provider,
        status=verification.status,
    )


@router.get(
    "/registration-sessions/{public_token}/member",
    response_model=PublicMember,
)
def get_public_member(
    public_token: str,
    db: Session = Depends(get_db),
) -> PublicMember:
    try:
        member = session_service.get_public_member(db, public_token)
    except SessionNotFound as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="session not found"
        ) from exc
    except SessionConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc

    return PublicMember(
        member_id=member.id,
        merchant_name=member.source_session.store.merchant.name,
        name=member.name,
        birth_date=member.birth_date,
        address=member.address,
        identity_verified=member.identity_verified,
        registered_at=member.created_at,
    )
