"""P-09：管理 API（認証 / 一覧 / 詳細 / members / audit-logs）。"""

import uuid

from fastapi.testclient import TestClient


def _run_flow(
    client: TestClient,
    store_id,
    *,
    required: list[str],
    verified_attributes: dict,
) -> str:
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
        json={"accepted": True, "attributes": required},
    )
    vid = client.post(
        f"/api/v1/public/registration-sessions/{token}/verifications"
    ).json()["verification_id"]
    client.post(
        f"/api/v1/mock/pf/verifications/{vid}/complete",
        json={
            "result": "SUCCESS",
            "subject_id": "s1",
            "verified_attributes": verified_attributes,
        },
    )
    return created["session_id"]


def test_admin_requires_key(client):
    assert client.get("/api/v1/admin/registration-sessions").status_code == 401
    assert (
        client.get(
            "/api/v1/admin/registration-sessions",
            headers={"X-Admin-Key": "wrong"},
        ).status_code
        == 401
    )


def test_admin_read_open_in_demo(client, monkeypatch):
    """APP_ENV=demo では参照 API をキー無しで開く（合成データのみの公開デモ）。"""
    monkeypatch.setenv("APP_ENV", "demo")
    res = client.get("/api/v1/admin/registration-sessions")
    assert res.status_code == 200
    assert res.json() == []


def test_admin_still_requires_key_in_production(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    assert client.get("/api/v1/admin/registration-sessions").status_code == 401


def test_admin_list_and_detail(client, demo_store, admin_headers):
    session_id = _run_flow(
        client,
        demo_store.id,
        required=["name", "birth_date", "address"],
        verified_attributes={
            "name": "山田 太郎",
            "birth_date": "1990-01-01",
            "address": "東京都渋谷区デモ1-2-3",
        },
    )

    rows = client.get(
        "/api/v1/admin/registration-sessions", headers=admin_headers
    ).json()
    assert any(r["session_id"] == session_id for r in rows)
    row = next(r for r in rows if r["session_id"] == session_id)
    assert row["status"] == "COMPLETED"
    assert row["verification_status"] == "VERIFIED"
    assert row["member_id"] is not None
    assert row["verification_method"] == "MOCK_JPKI_PF"

    detail = client.get(
        f"/api/v1/admin/registration-sessions/{session_id}", headers=admin_headers
    ).json()
    assert detail["consent"]["attributes"] == ["address", "birth_date", "name"]
    assert detail["verification"]["status"] == "VERIFIED"
    assert sorted(detail["verification"]["verified_attribute_codes"]) == [
        "address",
        "birth_date",
        "name",
    ]
    assert sorted(detail["provided_to_company"]) == ["address", "birth_date", "name"]
    assert detail["member"]["name"] == "山田 太郎"
    assert {log["event_type"] for log in detail["audit_logs"]} >= {
        "SESSION_CREATED",
        "CONSENT_ACCEPTED",
        "VERIFICATION_SUCCEEDED",
        "MEMBER_CREATED",
        "REGISTRATION_COMPLETED",
    }


def test_admin_age_mode_does_not_expose_birth_date(client, demo_store, admin_headers):
    session_id = _run_flow(
        client,
        demo_store.id,
        required=["age_over_20"],
        verified_attributes={"birth_date": "1990-01-01"},
    )
    detail = client.get(
        f"/api/v1/admin/registration-sessions/{session_id}", headers=admin_headers
    )
    assert detail.status_code == 200
    body = detail.json()
    assert body["member"] is None
    # verified_attributes はコードのみ（値は返さない）
    assert body["verification"]["verified_attribute_codes"] == ["birth_date"]
    assert "1990-01-01" not in detail.text


def test_admin_members_list(client, demo_store, admin_headers):
    _run_flow(
        client,
        demo_store.id,
        required=["name"],
        verified_attributes={"name": "田中 花子"},
    )
    members = client.get("/api/v1/admin/members", headers=admin_headers).json()
    assert any(m["name"] == "田中 花子" for m in members)


def test_admin_audit_logs_filter_by_session(client, demo_store, admin_headers):
    session_id = _run_flow(
        client,
        demo_store.id,
        required=["name"],
        verified_attributes={"name": "x"},
    )
    logs = client.get(
        "/api/v1/admin/audit-logs",
        params={"session_id": session_id},
        headers=admin_headers,
    ).json()
    assert logs
    assert {log["event_type"] for log in logs} >= {
        "SESSION_CREATED",
        "REGISTRATION_COMPLETED",
    }


def test_admin_session_not_found(client, admin_headers):
    res = client.get(
        f"/api/v1/admin/registration-sessions/{uuid.uuid4()}", headers=admin_headers
    )
    assert res.status_code == 404


def test_reset_requires_key(client):
    assert client.post("/api/v1/mock/reset").status_code == 401


def test_reset_clears_flow_data(client, demo_store, admin_headers):
    _run_flow(
        client,
        demo_store.id,
        required=["name"],
        verified_attributes={"name": "山田 太郎"},
    )
    assert client.get(
        "/api/v1/admin/registration-sessions", headers=admin_headers
    ).json()
    assert client.get("/api/v1/admin/members", headers=admin_headers).json()

    res = client.post("/api/v1/mock/reset", headers=admin_headers)
    assert res.status_code == 200

    assert client.get(
        "/api/v1/admin/registration-sessions", headers=admin_headers
    ).json() == []
    assert client.get("/api/v1/admin/members", headers=admin_headers).json() == []
    assert (
        client.get("/api/v1/admin/audit-logs", headers=admin_headers).json() == []
    )
