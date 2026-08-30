"""pytest 共通フィクスチャ。

方針 A：ローカルの PostgreSQL（Docker Compose）に専用の `honin_pass_test` DB を作り、
テストごとに 1 トランザクションを張って最後に rollback する（データを残さない）。

前提：`docker compose up` で postgres が起動していること。
接続先は環境変数 `TEST_DATABASE_URL`（無ければ localhost の compose postgres）。
"""

import os
from collections.abc import Iterator

# app.main を import する前に、テスト用の設定値を環境変数で固定する。
# 環境変数は backend/.env より優先されるので、開発者の .env に依存しない。
os.environ["ADMIN_API_KEY"] = "test-admin-key"
os.environ["APP_ENV"] = "local"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import get_settings
from app.main import app
from app.models import Base

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://honin:honin@localhost:5432/honin_pass_test",
)


def _ensure_test_database() -> None:
    """`honin_pass_test` が無ければ作る（管理用に既定の postgres DB へ接続）。"""
    url = make_url(TEST_DATABASE_URL)
    admin_url = url.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": url.database},
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin_engine.dispose()


@pytest.fixture(autouse=True)
def _fresh_settings() -> Iterator[None]:
    """設定の lru_cache をテストごとにクリアする。

    `monkeypatch.setenv("APP_ENV", ...)` で環境別の分岐を検証できるようにする。
    """
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    _ensure_test_database()
    eng = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """テストごとに外側トランザクションを張り、終了時に rollback。

    サービス層の `db.commit()` は SAVEPOINT の解放になり、外側の rollback で
    すべて巻き戻る（join_transaction_mode="create_savepoint"）。
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    """`get_db` をテスト用セッションへ差し替えた API クライアント。"""

    def _override_get_db() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def admin_headers() -> dict[str, str]:
    return {"X-Admin-Key": "test-admin-key"}


@pytest.fixture
def demo_store(db: Session):
    """テスト用の merchant + store を 1 件用意する。"""
    from app.models import Merchant, Store

    merchant = Merchant(name="テスト企業")
    db.add(merchant)
    db.flush()
    store = Store(
        merchant_id=merchant.id, name="テスト店舗", store_code="test-001"
    )
    db.add(store)
    db.flush()
    return store
