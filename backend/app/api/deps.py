"""ルーター共通の依存性。"""

from app.core.db import get_db

__all__ = ["get_db"]
