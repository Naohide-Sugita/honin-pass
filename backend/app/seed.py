"""デモ用データ（merchant / store）を投入する。

実行:
  venv  : python -m app.seed
  Docker: docker compose run --rm api python -m app.seed

同じ内容で複数回実行しても重複しない（store_code で判定）。
実在の個人情報は入れない。
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.models import Merchant, Store

DEMO_MERCHANT_NAME = "本人パスデモ株式会社"
DEMO_STORES = [
    {"name": "本人パスデモ渋谷店", "store_code": "demo-shibuya-001"},
]


def seed(db: Session | None = None) -> dict:
    """デモ用の merchant / store を用意し、その ID を返す（結合テストの起点に使う）。"""
    own = db is None
    db = db or SessionLocal()
    try:
        merchant = db.scalar(
            select(Merchant).where(Merchant.name == DEMO_MERCHANT_NAME)
        )
        if merchant is None:
            merchant = Merchant(name=DEMO_MERCHANT_NAME)
            db.add(merchant)
            db.flush()
            print(f"created merchant: {merchant.name} ({merchant.id})")
        else:
            print(f"merchant exists: {merchant.name} ({merchant.id})")

        stores: list[Store] = []
        for spec in DEMO_STORES:
            store = db.scalar(
                select(Store).where(Store.store_code == spec["store_code"])
            )
            if store is None:
                store = Store(merchant_id=merchant.id, **spec)
                db.add(store)
                db.flush()
                print(f"created store: {store.name} ({store.id})")
            else:
                print(f"store exists: {store.name} ({store.id})")
            stores.append(store)

        db.commit()
        return {
            "merchant_id": str(merchant.id),
            "stores": [
                {"store_id": str(s.id), "store_code": s.store_code, "name": s.name}
                for s in stores
            ],
        }
    finally:
        if own:
            db.close()


if __name__ == "__main__":
    seed()
