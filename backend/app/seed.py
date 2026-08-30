"""デモ用データ（merchant / store）を投入する。

実行:
  venv  : python -m app.seed
  Docker: docker compose run --rm api python -m app.seed

同じ内容で複数回実行しても重複しない（store_code で判定）。
実在の個人情報は入れない。
"""

from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import Merchant, Store

DEMO_MERCHANT_NAME = "本人パスデモ株式会社"
DEMO_STORES = [
    {"name": "本人パスデモ渋谷店", "store_code": "demo-shibuya-001"},
]


def seed() -> None:
    db = SessionLocal()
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

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
