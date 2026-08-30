"""本人パス API のエントリポイント。

ルーターは公開 / 店舗管理 / Mock で分け、業務ロジックは services/ に置く。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, callbacks, mock, public, sessions
from app.core.config import get_settings

# 必須の環境変数（DATABASE_URL など）が無ければ、ここで停止させる。
settings = get_settings()

app = FastAPI(title="本人パス API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(sessions.router)
app.include_router(public.router)
app.include_router(callbacks.router)
app.include_router(admin.router)

# Mock PF / seed API は production では無効
if settings.enable_mock_pf:
    app.include_router(mock.router)


@app.get("/healthz", tags=["health"])
@app.get("/api/v1/healthz", tags=["health"])
def healthz() -> dict[str, str]:
    """稼働確認用。DB や外部依存は見ない、プロセスが応答するかだけを返す。

    Cloud Run は `/healthz` を基盤側で横取りするため、公開環境では
    `/api/v1/healthz` を使う。
    """
    return {"status": "ok", "env": settings.app_env}
