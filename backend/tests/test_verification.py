"""P-07：Mock JPKI/PF（本人確認開始 / Mock 完了 / callback 冪等性）の単体テスト。"""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AuditLog,
    IdentityVerification,
    RegistrationSession,
    VerifiedAttribute,
)
from app.models.enums import AuditEventType, SessionStatus, VerificationStatus


def _consented_session(client: TestClient, store_id) -> dict:
    created = client.post(
        "/api/v1/registration-sessions",
        json={
            "store_id": str(store_id),
            "purpose": "会員登録および本人確認",
            "required_attributes": ["name", "birth_date", "address"],
            "expires_in_seconds": 600,
        },
    ).json()
    token = created["public_token"]
    client.get(f"/api/v1/public/registration-sessions/{token}")
    res = client.post(
        f"/api/v1/public/registration-sessions/{token}/consents",
        json={"accepted": True, "attributes": ["name", "birth_date", "address"]},
    )
    assert res.status_code == 201
    return created


def _start(client: TestClient, token: str):
    return client.post(f"/api/v1/public/registration-sessions/{token}/verifications")


def _count_events(db: Session, session_id, event_type: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.session_id == session_id)
        .where(AuditLog.event_type == event_type)
    )


def test_start_verification_transitions_to_verifying(client, demo_store, db):
    created = _consented_session(client, demo_store.id)
    res = _start(client, created["public_token"])

    assert res.status_code == 201, res.text
    body = res.json()
    assert body["status"] == VerificationStatus.PENDING
    assert body["provider"] == "mock_jpki_pf"

    session_id = uuid.UUID(created["session_id"])
    row = db.get(RegistrationSession, session_id)
    assert row.status == SessionStatus.VERIFYING

    ver = db.scalar(
        select(IdentityVerification).where(
            IdentityVerification.session_id == session_id
        )
    )
    assert ver.external_verification_id.startswith("mock-")
    assert _count_events(db, session_id, AuditEventType.VERIFICATION_STARTED) == 1


def test_start_verification_requires_consented(client, demo_store):
    created = client.post(
        "/api/v1/registration-sessions",
        json={
            "store_id": str(demo_store.id),
            "purpose": "x",
            "required_attributes": ["name"],
        },
    ).json()
    client.get(f"/api/v1/public/registration-sessions/{created['public_token']}")
    # 同意していない（OPENED）状態で開始 -> 409
    res = _start(client, created["public_token"])
    assert res.status_code == 409


def test_start_verification_twice_conflicts(client, demo_store):
    created = _consented_session(client, demo_store.id)
    first = _start(client, created["public_token"])
    second = _start(client, created["public_token"])
    assert first.status_code == 201
    assert second.status_code == 409


def test_mock_complete_success_sets_verified(client, demo_store, db):
    created = _consented_session(client, demo_store.id)
    ver_id = _start(client, created["public_token"]).json()["verification_id"]

    res = client.post(
        f"/api/v1/mock/pf/verifications/{ver_id}/complete",
        json={
            "result": "SUCCESS",
            "subject_id": "mock_subject_001",
            "verified_attributes": {
                "name": "山田 太郎",
                "birth_date": "1990-01-01",
                "address": "東京都渋谷区デモ1-2-3",
            },
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["status"] == VerificationStatus.VERIFIED
    # 検証成功はそのまま会員登録まで進み、セッションは COMPLETED になる（1 トランザクション）
    assert res.json()["session_status"] == SessionStatus.COMPLETED

    session_id = uuid.UUID(created["session_id"])
    ver = db.scalar(
        select(IdentityVerification).where(
            IdentityVerification.session_id == session_id
        )
    )
    assert ver.subject_id == "mock_subject_001"
    assert ver.verified_at is not None
    attrs = db.scalars(
        select(VerifiedAttribute).where(
            VerifiedAttribute.verification_id == ver.id
        )
    ).all()
    assert {a.attribute_code for a in attrs} == {"name", "birth_date", "address"}
    assert _count_events(db, session_id, AuditEventType.VERIFICATION_SUCCEEDED) == 1
    assert _count_events(db, session_id, AuditEventType.MEMBER_CREATED) == 1
    assert _count_events(db, session_id, AuditEventType.REGISTRATION_COMPLETED) == 1


def test_mock_complete_failure_sets_failed(client, demo_store, db):
    created = _consented_session(client, demo_store.id)
    ver_id = _start(client, created["public_token"]).json()["verification_id"]

    res = client.post(
        f"/api/v1/mock/pf/verifications/{ver_id}/complete",
        json={"result": "FAILED", "reason_code": "USER_CANCELLED"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == VerificationStatus.FAILED

    session_id = uuid.UUID(created["session_id"])
    ver = db.get(IdentityVerification, uuid.UUID(ver_id))
    assert ver.failure_reason_code == "USER_CANCELLED"
    assert db.get(RegistrationSession, session_id).status == (
        SessionStatus.VERIFICATION_FAILED
    )
    assert _count_events(db, session_id, AuditEventType.VERIFICATION_FAILED) == 1


def test_mock_complete_is_idempotent(client, demo_store, db):
    created = _consented_session(client, demo_store.id)
    ver_id = _start(client, created["public_token"]).json()["verification_id"]
    body = {
        "result": "SUCCESS",
        "subject_id": "s1",
        "verified_attributes": {"name": "山田 太郎"},
    }
    first = client.post(f"/api/v1/mock/pf/verifications/{ver_id}/complete", json=body)
    second = client.post(f"/api/v1/mock/pf/verifications/{ver_id}/complete", json=body)
    assert first.status_code == second.status_code == 200
    assert second.json()["status"] == VerificationStatus.VERIFIED

    session_id = uuid.UUID(created["session_id"])
    attr_count = db.scalar(
        select(func.count())
        .select_from(VerifiedAttribute)
        .join(IdentityVerification)
        .where(IdentityVerification.session_id == session_id)
    )
    assert attr_count == 1
    assert _count_events(db, session_id, AuditEventType.VERIFICATION_SUCCEEDED) == 1


def test_mock_complete_unknown_verification_404(client):
    res = client.post(
        f"/api/v1/mock/pf/verifications/{uuid.uuid4()}/complete",
        json={"result": "SUCCESS"},
    )
    assert res.status_code == 404


def test_provider_callback_applies_and_is_idempotent(client, demo_store, db):
    created = _consented_session(client, demo_store.id)
    _start(client, created["public_token"])

    session_id = uuid.UUID(created["session_id"])
    ver = db.scalar(
        select(IdentityVerification).where(
            IdentityVerification.session_id == session_id
        )
    )
    payload = {
        "external_verification_id": ver.external_verification_id,
        "result": "SUCCESS",
        "verified_attributes": {"name": "山田 太郎"},
    }
    first = client.post("/api/v1/provider-callbacks/mock_jpki_pf", json=payload)
    second = client.post("/api/v1/provider-callbacks/mock_jpki_pf", json=payload)
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["status"] == VerificationStatus.VERIFIED

    attr_count = db.scalar(
        select(func.count())
        .select_from(VerifiedAttribute)
        .where(VerifiedAttribute.verification_id == ver.id)
    )
    assert attr_count == 1
    assert _count_events(db, session_id, AuditEventType.VERIFICATION_SUCCEEDED) == 1
