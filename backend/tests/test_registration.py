"""P-08：企業 DB 連携（属性フィルタリング / 会員登録 / 年齢確認モード / rollback）。"""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Member, RegistrationSession
from app.models.enums import AuditEventType, SessionStatus


def _flow(
    client: TestClient,
    store_id,
    *,
    required: list[str],
    consent: list[str] | None = None,
) -> str:
    """session 作成 → open → consent → verification 開始まで進め、verification_id を返す。"""
    created = client.post(
        "/api/v1/registration-sessions",
        json={
            "store_id": str(store_id),
            "purpose": "テスト",
            "required_attributes": required,
        },
    ).json()
    token = created["public_token"]
    client.get(f"/api/v1/public/registration-sessions/{token}")
    client.post(
        f"/api/v1/public/registration-sessions/{token}/consents",
        json={"accepted": True, "attributes": consent if consent is not None else required},
    )
    vid = client.post(
        f"/api/v1/public/registration-sessions/{token}/verifications"
    ).json()["verification_id"]
    return token, vid


def _complete(client: TestClient, vid: str, verified_attributes: dict):
    return client.post(
        f"/api/v1/mock/pf/verifications/{vid}/complete",
        json={
            "result": "SUCCESS",
            "subject_id": "s1",
            "verified_attributes": verified_attributes,
        },
    )


def _session(db: Session, token: str) -> RegistrationSession:
    return db.scalar(
        select(RegistrationSession).where(
            RegistrationSession.public_token == token
        )
    )


def _count_events(db: Session, session_id, event_type: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.session_id == session_id)
        .where(AuditLog.event_type == event_type)
    )


def test_member_registration_stores_intersection(client, demo_store, db):
    token, vid = _flow(
        client, demo_store.id, required=["name", "birth_date", "address"]
    )
    res = _complete(
        client,
        vid,
        {
            "name": "山田 太郎",
            "birth_date": "1990-01-01",
            "address": "東京都渋谷区デモ1-2-3",
        },
    )
    assert res.status_code == 200
    session = _session(db, token)
    assert session.status == SessionStatus.COMPLETED

    member = db.scalar(
        select(Member).where(Member.source_session_id == session.id)
    )
    assert member is not None
    assert member.name == "山田 太郎"
    assert member.birth_date.isoformat() == "1990-01-01"
    assert member.address == "東京都渋谷区デモ1-2-3"
    assert member.identity_verified is True


def test_minimal_disclosure_pf_returns_more_than_consented(client, demo_store, db):
    # 企業要求は氏名・生年月日・住所だが、同意は氏名・生年月日のみ
    token, vid = _flow(
        client,
        demo_store.id,
        required=["name", "birth_date", "address"],
        consent=["name", "birth_date"],
    )
    # PF は住所まで返す
    res = _complete(
        client,
        vid,
        {
            "name": "山田 太郎",
            "birth_date": "1990-01-01",
            "address": "東京都渋谷区デモ1-2-3",
        },
    )
    assert res.status_code == 200
    session = _session(db, token)
    member = db.scalar(
        select(Member).where(Member.source_session_id == session.id)
    )
    assert member.name == "山田 太郎"
    assert member.birth_date is not None
    # 同意していない住所は保存されない
    assert member.address is None


def test_age_verification_mode_pass(client, demo_store, db):
    token, vid = _flow(client, demo_store.id, required=["age_over_20"])
    # PF は birth_date を返した想定（20 歳以上）
    res = _complete(client, vid, {"birth_date": "1990-01-01"})
    assert res.status_code == 200

    session = _session(db, token)
    assert session.status == SessionStatus.COMPLETED
    # 会員は作られない
    assert db.scalar(
        select(func.count()).select_from(Member).where(
            Member.source_session_id == session.id
        )
    ) == 0
    completed = db.scalar(
        select(AuditLog)
        .where(AuditLog.session_id == session.id)
        .where(AuditLog.event_type == AuditEventType.REGISTRATION_COMPLETED)
    )
    assert completed.required_condition == "AGE_OVER_20"
    assert completed.result == "PASS"


def test_age_verification_mode_fail(client, demo_store, db):
    token, vid = _flow(client, demo_store.id, required=["age_over_20"])
    res = _complete(client, vid, {"birth_date": "2015-01-01"})  # 20 歳未満
    assert res.status_code == 200

    session = _session(db, token)
    assert session.status == SessionStatus.COMPLETED
    completed = db.scalar(
        select(AuditLog)
        .where(AuditLog.session_id == session.id)
        .where(AuditLog.event_type == AuditEventType.REGISTRATION_COMPLETED)
    )
    assert completed.result == "FAIL"


def test_age_verification_without_birth_date_fails_registration(client, demo_store, db):
    token, vid = _flow(client, demo_store.id, required=["age_over_20"])
    res = _complete(client, vid, {})  # PF から birth_date が来ない
    assert res.status_code == 200

    session = _session(db, token)
    assert session.status == SessionStatus.REGISTRATION_FAILED
    assert _count_events(db, session.id, AuditEventType.REGISTRATION_FAILED) == 1
    assert _count_events(db, session.id, AuditEventType.REGISTRATION_COMPLETED) == 0


def test_bad_birth_date_rolls_back(client, demo_store, db):
    token, vid = _flow(
        client, demo_store.id, required=["name", "birth_date"]
    )
    res = _complete(client, vid, {"name": "山田 太郎", "birth_date": "not-a-date"})
    assert res.status_code == 200

    session = _session(db, token)
    assert session.status == SessionStatus.REGISTRATION_FAILED
    assert db.scalar(
        select(func.count()).select_from(Member).where(
            Member.source_session_id == session.id
        )
    ) == 0


def test_complete_is_idempotent_no_duplicate_member(client, demo_store, db):
    token, vid = _flow(
        client, demo_store.id, required=["name", "birth_date", "address"]
    )
    body = {
        "name": "山田 太郎",
        "birth_date": "1990-01-01",
        "address": "東京都渋谷区デモ1-2-3",
    }
    _complete(client, vid, body)
    _complete(client, vid, body)

    session = _session(db, token)
    assert db.scalar(
        select(func.count()).select_from(Member).where(
            Member.source_session_id == session.id
        )
    ) == 1
    assert _count_events(db, session.id, AuditEventType.REGISTRATION_COMPLETED) == 1


def test_public_get_after_completion_returns_result(client, demo_store):
    token, vid = _flow(
        client, demo_store.id, required=["name", "birth_date"]
    )
    _complete(client, vid, {"name": "山田 太郎", "birth_date": "1990-01-01"})

    res = client.get(f"/api/v1/public/registration-sessions/{token}")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == SessionStatus.COMPLETED
    assert body["result"]["mode"] == "member_registration"
    assert sorted(body["result"]["provided_attributes"]) == ["birth_date", "name"]
    assert body["result"]["verification_method"] == "MOCK_JPKI_PF"
    assert body["result"]["failed"] is False


def test_public_member_available_after_completion(client, demo_store):
    token, vid = _flow(
        client, demo_store.id, required=["name", "birth_date", "address"]
    )
    # 完了前は 409
    assert (
        client.get(f"/api/v1/public/registration-sessions/{token}/member").status_code
        == 409
    )

    _complete(
        client,
        vid,
        {
            "name": "山田 太郎",
            "birth_date": "1990-01-01",
            "address": "東京都渋谷区デモ1-2-3",
        },
    )
    res = client.get(f"/api/v1/public/registration-sessions/{token}/member")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "山田 太郎"
    assert body["birth_date"] == "1990-01-01"
    assert body["identity_verified"] is True
    assert body["merchant_name"] == "テスト企業"


def test_public_member_not_available_in_age_mode(client, demo_store):
    token, vid = _flow(client, demo_store.id, required=["age_over_20"])
    _complete(client, vid, {"birth_date": "1990-01-01"})
    assert (
        client.get(f"/api/v1/public/registration-sessions/{token}/member").status_code
        == 409
    )
