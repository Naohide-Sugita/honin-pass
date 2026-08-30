"""DB エンジンとセッション。

接続先は `DATABASE_URL`（`app/core/config.py`）。Neon などアイドルで切れる接続を
想定し、小さめのプール + `pool_pre_ping=True` にする（CLAUDE.md §3）。
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_settings = get_settings()

engine = create_engine(
    _settings.sqlalchemy_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI 依存性。リクエストごとにセッションを開き、確実に閉じる。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
