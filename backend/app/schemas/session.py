"""登録セッション関連の入出力スキーマ。"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AttributeCode


class RegistrationSessionCreate(BaseModel):
    """店舗管理からのセッション作成リクエスト。"""

    store_id: uuid.UUID
    purpose: str = Field(min_length=1, max_length=500)
    # 未知の属性コードは弾く（AttributeCode の値のみ許可）
    required_attributes: list[AttributeCode] = Field(min_length=1)
    expires_in_seconds: int = Field(default=600, ge=60, le=3600)


class RegistrationSessionCreated(BaseModel):
    """セッション作成レスポンス（店舗管理向け）。"""

    model_config = ConfigDict(from_attributes=True)

    session_id: uuid.UUID
    public_token: str
    registration_url: str
    status: str
    expires_at: datetime


class PublicSession(BaseModel):
    """ユーザー向けセッション取得レスポンス。

    内部 ID（store_id / session_id）は返さない。表示に必要な最小限だけ。
    """

    merchant_name: str
    store_name: str
    purpose: str
    required_attributes: list[str]
    status: str
    expires_at: datetime
