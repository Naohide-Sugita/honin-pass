"""管理 API の認証。MVP は共有キー（X-Admin-Key ヘッダ）。

本番は OIDC / セッション等に差し替える前提。空キー設定時は常に 401（fail closed）。
"""

import secrets

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    expected = get_settings().admin_api_key
    if not expected or not x_admin_key or not secrets.compare_digest(
        x_admin_key, expected
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="admin key required",
        )
