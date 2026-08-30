"""本人確認の入出力スキーマ。"""

import uuid

from pydantic import BaseModel, Field


class VerificationStarted(BaseModel):
    """本人確認開始レスポンス。"""

    verification_id: uuid.UUID
    provider: str
    status: str  # PENDING


class MockComplete(BaseModel):
    """Mock 完了リクエスト（デモ専用）。

    SUCCESS のときは verified_attributes、FAILED のときは reason_code を使う。
    """

    result: str = Field(pattern="^(SUCCESS|FAILED)$")
    subject_id: str | None = None
    verified_attributes: dict[str, str] = Field(default_factory=dict)
    reason_code: str | None = None


class VerificationView(BaseModel):
    verification_id: uuid.UUID
    status: str
    session_status: str
