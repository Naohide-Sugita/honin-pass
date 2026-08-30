"""MVP 用の Mock。実 JPKI / PF へは接続しない。

「本人確認が開始され、あとから成功 / 失敗の結果が返る」という PF の振る舞いだけを
擬似的に再現する。成功 / 失敗は Mock 完了 API（デモ専用）から与える。
"""

import secrets
from datetime import UTC, datetime

from app.providers.base import IdentityProviderAdapter, VerificationResult

PROVIDER_NAME = "mock_jpki_pf"


class MockJpkiProviderAdapter(IdentityProviderAdapter):
    name = PROVIDER_NAME

    def start_verification(
        self, *, session_id: str, consented_attributes: list[str]
    ) -> str:
        # 実 PF では PF が採番する。Mock は推測しづらい擬似 ID を返す。
        return f"mock-{secrets.token_hex(8)}"

    def normalize_callback(self, payload: dict) -> VerificationResult:
        external_id = payload["external_verification_id"]
        if payload.get("result") == "SUCCESS":
            return VerificationResult(
                provider=self.name,
                external_verification_id=external_id,
                status="VERIFIED",
                subject_id=payload.get("subject_id"),
                verified_at=datetime.now(UTC),
                verified_attributes={
                    str(k): str(v)
                    for k, v in (payload.get("verified_attributes") or {}).items()
                },
            )
        return VerificationResult(
            provider=self.name,
            external_verification_id=external_id,
            status="FAILED",
            failure_reason_code=payload.get("reason_code") or "UNKNOWN",
        )
