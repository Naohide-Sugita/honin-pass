"""デモ用データ（merchant / store）を投入する。

実行:
  venv  : python -m app.seed
  Docker: docker compose run --rm api python -m app.seed

同じ内容で複数回実行しても重複しない（store_code で判定）。
実在の企業・個人の情報は入れない（すべて架空）。
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.models import Merchant, Store

# 架空の企業と店舗。store_code で冪等判定する。
DEMO_MERCHANTS = [
    {
        "name": "本人パスデモ株式会社",
        "stores": [
            {"name": "本人パスデモ渋谷店", "store_code": "demo-shibuya-001"},
        ],
    },
    {
        "name": "カラオケ ミライ",
        "stores": [
            {"name": "カラオケ ミライ 渋谷店", "store_code": "karaoke-mirai-001"},
        ],
    },
]


def seed(db: Session | None = None) -> dict:
    """デモ用の merchant / store を用意し、その ID を返す（結合テスト・デモの起点）。"""
    own = db is None
    db = db or SessionLocal()
    try:
        merchants_out: list[dict] = []
        stores_out: list[dict] = []
        for m_spec in DEMO_MERCHANTS:
            merchant = db.scalar(
                select(Merchant).where(Merchant.name == m_spec["name"])
            )
            if merchant is None:
                merchant = Merchant(name=m_spec["name"])
                db.add(merchant)
                db.flush()
                print(f"created merchant: {merchant.name} ({merchant.id})")
            merchants_out.append({"merchant_id": str(merchant.id), "name": merchant.name})

            for s_spec in m_spec["stores"]:
                store = db.scalar(
                    select(Store).where(Store.store_code == s_spec["store_code"])
                )
                if store is None:
                    store = Store(merchant_id=merchant.id, **s_spec)
                    db.add(store)
                    db.flush()
                    print(f"created store: {store.name} ({store.id})")
                stores_out.append(
                    {
                        "store_id": str(store.id),
                        "store_code": store.store_code,
                        "name": store.name,
                        "merchant_name": merchant.name,
                    }
                )

        db.commit()
        # 後方互換のため merchant_id は先頭 merchant を残す
        return {
            "merchant_id": merchants_out[0]["merchant_id"],
            "merchants": merchants_out,
            "stores": stores_out,
        }
    finally:
        if own:
            db.close()


if __name__ == "__main__":
    seed()
