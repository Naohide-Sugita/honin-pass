"""会員登録処理（本人確認成功後、1 トランザクション。CLAUDE.md §7）。

属性フィルタリング（本人パスの核心）:
  企業へ渡してよいのは「PF から取得した属性 ∩ 同意した属性 ∩ 企業が要求した属性」だけ。

モード:
  member_registration ... 上記 intersection を members へ登録
  age_verification    ... members は作らず、20 歳以上かの PASS/FAIL だけを監査へ残す
"""

from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from app.models import IdentityVerification, Member, RegistrationSession, VerifiedAttribute
from app.models.enums import (
    ActorType,
    AgeCheckResult,
    AttributeCode,
    AuditEventType,
    SessionStatus,
    VerificationStatus,
)
from app.providers import VerificationResult
from app.services.audit import record_event

AGE_THRESHOLD = 20
VERIFICATION_METHOD = "MOCK_JPKI_PF"
REQUIRED_CONDITION_AGE_OVER_20 = "AGE_OVER_20"

_DONE_STATUSES = {SessionStatus.COMPLETED, SessionStatus.REGISTRATION_FAILED}


def is_age_verification_mode(session: RegistrationSession) -> bool:
    return set(session.required_attributes) == {AttributeCode.AGE_OVER_20.value}


def _age_on(birth: date, as_of: date) -> int:
    return (
        as_of.year
        - birth.year
        - ((as_of.month, as_of.day) < (birth.month, birth.day))
    )


def complete_registration(
    db: Session,
    verification: IdentityVerification,
    result: VerificationResult,
) -> RegistrationSession:
    """検証成功を受けて、会員登録 / 年齢判定までを 1 トランザクションで確定する。"""
    session = verification.session
    if SessionStatus(session.status) in _DONE_STATUSES:
        return session  # 二重実行しない

    now = datetime.now(UTC)
    verified_at = result.verified_at or now

    try:
        # 1-2. verification を VERIFIED にし、検証済み属性を保存
        verification.status = VerificationStatus.VERIFIED
        verification.subject_id = result.subject_id
        verification.verified_at = verified_at
        for code, value in result.verified_attributes.items():
            db.add(
                VerifiedAttribute(
                    verification_id=verification.id,
                    attribute_code=code,
                    attribute_value=value,
                    verified_at=verified_at,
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

        # モード別の確定処理。REGISTRATION_COMPLETED へ載せる追加項目を返す。
        if is_age_verification_mode(session):
            extra = _complete_age_check(db, session, result, now)
        else:
            extra = _complete_member_registration(db, session, result, verified_at)

        # 7-8. セッション完了
        session.status = SessionStatus.COMPLETED
        session.completed_at = now
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.REGISTRATION_COMPLETED,
            actor_type=ActorType.SYSTEM,
            provider=result.provider,
            metadata={"verification_method": VERIFICATION_METHOD},
            **extra,
        )
        db.commit()
    except Exception as exc:
        db.rollback()
        # 失敗は別トランザクションで記録し、セッションを REGISTRATION_FAILED に
        session = db.get(RegistrationSession, session.id)
        session.status = SessionStatus.REGISTRATION_FAILED
        record_event(
            db,
            session_id=session.id,
            event_type=AuditEventType.REGISTRATION_FAILED,
            actor_type=ActorType.SYSTEM,
            result="ERROR",
            metadata={"error": type(exc).__name__, "detail": str(exc)[:300]},
        )
        db.commit()

    db.refresh(session)
    return session


def _allowed_attributes(
    session: RegistrationSession, result: VerificationResult
) -> list[str]:
    """PF 取得 ∩ 同意 ∩ 要求。"""
    consented = {a.attribute_code for a in session.consent.attributes}
    required = set(session.required_attributes)
    from_pf = set(result.verified_attributes)
    return sorted(from_pf & consented & required)


def _complete_member_registration(
    db: Session,
    session: RegistrationSession,
    result: VerificationResult,
    verified_at: datetime,
) -> dict:
    allowed = _allowed_attributes(session, result)
    pf = result.verified_attributes

    data: dict = {}
    if AttributeCode.NAME.value in allowed:
        data["name"] = pf["name"]
    if AttributeCode.BIRTH_DATE.value in allowed:
        data["birth_date"] = date.fromisoformat(pf["birth_date"])
    if AttributeCode.ADDRESS.value in allowed:
        data["address"] = pf["address"]

    member = Member(
        merchant_id=session.store.merchant_id,
        source_session_id=session.id,
        identity_verified=True,
        identity_verified_at=verified_at,
        **data,
    )
    db.add(member)
    db.flush()
    record_event(
        db,
        session_id=session.id,
        event_type=AuditEventType.MEMBER_CREATED,
        actor_type=ActorType.SYSTEM,
        provider=result.provider,
        provided_attributes={"attributes": allowed},
    )
    return {"provided_attributes": {"attributes": allowed}}


def _complete_age_check(
    db: Session,
    session: RegistrationSession,
    result: VerificationResult,
    now: datetime,
) -> dict:
    # MVP: PF が birth_date を返した想定で本人パス内部で判定する。
    birth_raw = result.verified_attributes.get(AttributeCode.BIRTH_DATE.value)
    if not birth_raw:
        raise ValueError("age verification requires birth_date from provider")
    passed = _age_on(date.fromisoformat(birth_raw), now.date()) >= AGE_THRESHOLD
    outcome = AgeCheckResult.PASS if passed else AgeCheckResult.FAIL

    # members は作らない。店舗側へは条件・結果・方式・日時だけ残す（生年月日は残さない）。
    return {
        "required_condition": REQUIRED_CONDITION_AGE_OVER_20,
        "result": outcome.value,
        "provided_attributes": {"attributes": []},
    }
