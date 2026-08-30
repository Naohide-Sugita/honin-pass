"""アプリ設定。環境変数（または backend/.env）から読み込む。

必須の環境変数が無い場合は、起動時に分かりやすいエラーで停止させる
（`04-python-rules.md`：必須の環境変数がない場合は処理を開始しない）。
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 実行環境。"local" / "demo" / "production"。
    #   local      : ローカル開発（Docker Compose）
    #   demo       : デプロイ済みの動作デモ（実 PF が無いので Mock PF を有効のままにする）
    #   production : 本番想定（Mock PF は無効）
    app_env: str = Field(default="local")

    # PostgreSQL 接続文字列（必須）。例: postgresql+psycopg://user:pass@host:5432/dbname
    # Neon 等が渡す postgresql:// 形式は psycopg ドライバ指定へ正規化する。
    database_url: str

    # ユーザー向け登録 URL の基底。registration_url = {public_base_url}/r/{public_token}
    public_base_url: str = Field(default="http://localhost:3000")

    # CORS 許可オリジン（カンマ区切り）。フロント（Next.js）からの呼び出しを許可する。
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000"
    )

    # 管理 API のキー。空なら管理 API は常に 401（fail closed）。
    admin_api_key: str = Field(default="")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        """SQLAlchemy / Alembic 用の接続 URL。ドライバ未指定なら psycopg を補う。"""
        url = self.database_url
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"

    @property
    def enable_mock_pf(self) -> bool:
        """Mock PF / seed API を有効にするか。production 以外で有効。"""
        return self.app_env != "production"


@lru_cache
def get_settings() -> Settings:
    """設定を1度だけ読み込んで使い回す。

    必須値が無いと pydantic が ValidationError を送出し、起動が止まる。
    """
    return Settings()
