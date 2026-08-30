"""登録セッション関連の入出力スキーマ。"""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AttributeCode


class RegistrationSessionCreate(BaseModel):
    """店舗管理からのセッション作成リクエスト。"""

    store_id: uuid.UUID
    purpose: str = Field(min_length=1, max_length=500)
    # 未知の属性コードは弾く（AttributeCode の値のみ許可）
    required_attributes: list[AttributeCode] = Field(min_length=1)
    # 下限を短くしているのは結合テストで期限切れを再現するため。運用上は 600 前後。
    expires_in_seconds: int = Field(default=600, ge=1, le=3600)


class RegistrationSessionCreated(BaseModel):
    """セッション作成レスポンス（店舗管理向け）。"""

    model_config = ConfigDict(from_attributes=True)

    session_id: uuid.UUID
    public_token: str
    registration_url: str
    status: str
    expires_at: datetime


class PublicSessionResult(BaseModel):
    """完了 / 登録失敗時の結果表示用。生年月日などの値は含めない。"""

    mode: str  # member_registration / age_verification
    provided_attributes: list[str]
    age_check_result: str | None = None  # PASS / FAIL（年齢確認モードのみ）
    verification_method: str
    verified_at: str | None = None
    failed: bool = False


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
    result: PublicSessionResult | None = None


class PublicMember(BaseModel):
    """会員登録の結果、企業側に登録された会員データ。

    企業が自社の会員 DB に受け取った値を、自社のマイページ等で表示する想定。
    セッションが COMPLETED で会員が作られている場合のみ返す。
    """

    member_id: uuid.UUID
    merchant_name: str
    name: str | None = None
    birth_date: date | None = None
    address: str | None = None
    identity_verified: bool
    registered_at: datetime
