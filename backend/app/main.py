"""本人パス API のエントリポイント。

現時点ではヘルスチェックのみ。セッション / 同意 / 本人確認 / 会員登録 / 監査ログの
ルーターは以降の工程で `app/api/` に追加し、ここで include する。
"""

from fastapi import FastAPI

from app.core.config import get_settings

# 必須の環境変数（DATABASE_URL など）が無ければ、ここで停止させる。
settings = get_settings()

app = FastAPI(title="本人パス API", version="0.1.0")


@app.get("/healthz", tags=["health"])
def healthz() -> dict[str, str]:
    """稼働確認用。DB や外部依存は見ない、プロセスが応答するかだけを返す。"""
    return {"status": "ok", "env": settings.app_env}
