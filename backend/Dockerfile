# ローカル開発用。本番向けの多段ビルド最適化は将来対応。
FROM python:3.12-slim

WORKDIR /app

# 依存を先に入れてレイヤキャッシュを効かせる
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# --reload はソースをマウントしている前提（docker-compose.yml）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
