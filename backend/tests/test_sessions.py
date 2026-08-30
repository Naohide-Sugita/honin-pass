"""P-05：登録セッション作成 / 公開取得 / 状態遷移 / QR の単体テスト。"""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, RegistrationSession
from app.models.enums import AuditEventType, SessionStatus


def _create_session(client: TestClient, store_id, **overrides) -> dict:
    body = {
        "store_id": str(store_id),
        "purpose": "会員登録および本人確認",
        "required_attributes": ["name", "birth_date", "address"],
        "expires_in_seconds": 600,
    }
    body.update(overrides)
    res = client.post("/api/v1/registration-sessions", json=body)
    assert res.status_code == 201, res.text
    return res.json()


def _count_events(db: Session, session_id, event_type: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.session_id == session_id)
        .where(AuditLog.event_type == event_type)
    )


def test_create_session_success(client, demo_store, db):
    data = _create_session(client, demo_store.id)

    assert data["status"] == SessionStatus.CREATED
    assert data["public_token"]
    assert data["registration_url"].endswith(data["public_token"])

    row = db.get(RegistrationSession, uuid.UUID(data["session_id"]))
    assert row is not None
    assert row.store_id == demo_store.id
    assert row.required_attributes == ["name", "birth_date", "address"]
    assert _count_events(db, row.id, AuditEventType.SESSION_CREATED) == 1


def test_create_session_unknown_store_returns_404(client):
    res = client.post(
        "/api/v1/registration-sessions",
        json={
            "store_id": str(uuid.uuid4()),
            "purpose": "x",
            "required_attributes": ["name"],
        },
    )
    assert res.status_code == 404


def test_create_session_rejects_unknown_attribute(client, demo_store):
    res = client.post(
        "/api/v1/registration-sessions",
        json={
            "store_id": str(demo_store.id),
            "purpose": "x",
            "required_attributes": ["sex"],
        },
    )
    assert res.status_code == 422


def test_public_get_transitions_created_to_opened(client, demo_store, db):
    created = _create_session(client, demo_store.id)
    token = created["public_token"]

    res = client.get(f"/api/v1/public/registration-sessions/{token}")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == SessionStatus.OPENED
    assert body["merchant_name"] == "テスト企業"
    assert body["store_name"] == "テスト店舗"

    row = db.get(RegistrationSession, uuid.UUID(created["session_id"]))
    assert row.status == SessionStatus.OPENED
    assert row.opened_at is not None
    assert _count_events(db, row.id, AuditEventType.SESSION_OPENED) == 1


def test_public_get_is_idempotent(client, demo_store, db):
    created = _create_session(client, demo_store.id)
    token = created["public_token"]

    first = client.get(f"/api/v1/public/registration-sessions/{token}")
    second = client.get(f"/api/v1/public/registration-sessions/{token}")
    assert first.status_code == second.status_code == 200
    assert second.json()["status"] == SessionStatus.OPENED

    session_id = uuid.UUID(created["session_id"])
    assert _count_events(db, session_id, AuditEventType.SESSION_OPENED) == 1


def test_public_get_expired_returns_410(client, demo_store, db):
    created = _create_session(client, demo_store.id)
    session_id = uuid.UUID(created["session_id"])

    row = db.get(RegistrationSession, session_id)
    row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.flush()

    res = client.get(
        f"/api/v1/public/registration-sessions/{created['public_token']}"
    )
    assert res.status_code == 410

    db.refresh(row)
    assert row.status == SessionStatus.EXPIRED
    assert _count_events(db, session_id, AuditEventType.SESSION_EXPIRED) == 1


def test_public_get_unknown_token_returns_404(client):
    res = client.get("/api/v1/public/registration-sessions/does-not-exist")
    assert res.status_code == 404


def test_public_response_excludes_internal_ids(client, demo_store):
    token = _create_session(client, demo_store.id)["public_token"]
    body = client.get(
        f"/api/v1/public/registration-sessions/{token}"
    ).json()
    assert "store_id" not in body
    assert "session_id" not in body
    assert "id" not in body


def test_qr_endpoint_returns_png(client, demo_store):
    session_id = _create_session(client, demo_store.id)["session_id"]
    res = client.get(f"/api/v1/registration-sessions/{session_id}/qr")
    assert res.status_code == 200
    assert res.headers["content-type"] == "image/png"
    assert res.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_qr_unknown_session_returns_404(client):
    res = client.get(f"/api/v1/registration-sessions/{uuid.uuid4()}/qr")
    assert res.status_code == 404
