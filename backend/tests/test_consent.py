"""P-06：同意（consent API）の単体テスト。"""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Consent, RegistrationSession
from app.models.enums import AuditEventType, SessionStatus


def _open_session(
    client: TestClient, store_id, required=("name", "birth_date", "address")
) -> dict:
    res = client.post(
        "/api/v1/registration-sessions",
        json={
            "store_id": str(store_id),
            "purpose": "会員登録および本人確認",
            "required_attributes": list(required),
            "expires_in_seconds": 600,
        },
    )
    assert res.status_code == 201, res.text
    created = res.json()
    # GET で OPENED へ遷移させる（QR 読取に相当）
    got = client.get(
        f"/api/v1/public/registration-sessions/{created['public_token']}"
    )
    assert got.status_code == 200
    return created


def _count_events(db: Session, session_id, event_type: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.session_id == session_id)
        .where(AuditLog.event_type == event_type)
    )


def _consent(client: TestClient, token: str, accepted: bool, attributes):
    return client.post(
        f"/api/v1/public/registration-sessions/{token}/consents",
        json={"accepted": accepted, "attributes": attributes},
    )


def test_consent_accept_creates_consent_and_transitions(client, demo_store, db):
    created = _open_session(client, demo_store.id)
    res = _consent(client, created["public_token"], True, ["name", "birth_date", "address"])

    assert res.status_code == 201, res.text
    assert res.json()["session_status"] == SessionStatus.CONSENTED

    session_id = uuid.UUID(created["session_id"])
    row = db.get(RegistrationSession, session_id)
    assert row.status == SessionStatus.CONSENTED

    consent = db.scalar(select(Consent).where(Consent.session_id == session_id))
    assert consent is not None
    assert consent.accepted is True
    assert sorted(a.attribute_code for a in consent.attributes) == [
        "address",
        "birth_date",
        "name",
    ]
    assert _count_events(db, session_id, AuditEventType.CONSENT_ACCEPTED) == 1


def test_consent_snapshots_purpose_and_recipient(client, demo_store, db):
    created = _open_session(client, demo_store.id)
    _consent(client, created["public_token"], True, ["name"])

    consent = db.scalar(
        select(Consent).where(
            Consent.session_id == uuid.UUID(created["session_id"])
        )
    )
    assert consent.purpose_snapshot == "会員登録および本人確認"
    assert consent.recipient_snapshot == "テスト企業"


def test_consent_reject_cancels_session_without_pii(client, demo_store, db):
    created = _open_session(client, demo_store.id)
    res = _consent(client, created["public_token"], False, [])

    assert res.status_code == 201
    session_id = uuid.UUID(created["session_id"])
    row = db.get(RegistrationSession, session_id)
    assert row.status == SessionStatus.CANCELLED

    assert db.scalar(
        select(func.count()).select_from(Consent).where(Consent.session_id == session_id)
    ) == 0
    assert _count_events(db, session_id, AuditEventType.CONSENT_REJECTED) == 1


def test_consent_rejects_attribute_outside_required(client, demo_store):
    created = _open_session(client, demo_store.id, required=("name", "birth_date"))
    res = _consent(client, created["public_token"], True, ["name", "address"])
    assert res.status_code == 422


def test_consent_accept_with_empty_attributes_rejected(client, demo_store):
    created = _open_session(client, demo_store.id)
    res = _consent(client, created["public_token"], True, [])
    assert res.status_code == 422


def test_consent_subset_of_required_is_allowed(client, demo_store, db):
    created = _open_session(client, demo_store.id)
    res = _consent(client, created["public_token"], True, ["name", "birth_date"])
    assert res.status_code == 201

    consent = db.scalar(
        select(Consent).where(
            Consent.session_id == uuid.UUID(created["session_id"])
        )
    )
    assert sorted(a.attribute_code for a in consent.attributes) == [
        "birth_date",
        "name",
    ]


def test_consent_twice_conflicts(client, demo_store):
    created = _open_session(client, demo_store.id)
    first = _consent(client, created["public_token"], True, ["name"])
    second = _consent(client, created["public_token"], True, ["name"])
    assert first.status_code == 201
    assert second.status_code == 409


def test_consent_on_expired_session_returns_410(client, demo_store, db):
    created = _open_session(client, demo_store.id)
    row = db.get(RegistrationSession, uuid.UUID(created["session_id"]))
    row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.flush()

    res = _consent(client, created["public_token"], True, ["name"])
    assert res.status_code == 410


def test_consent_unknown_token_returns_404(client):
    res = _consent(client, "nope", True, ["name"])
    assert res.status_code == 404
