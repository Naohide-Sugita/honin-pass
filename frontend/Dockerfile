# ローカル開発用。本番向けの standalone ビルドは将来対応。
FROM node:24-slim

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 3000

# コンテナ外からアクセスできるよう 0.0.0.0 で待ち受ける
CMD ["npm", "run", "dev", "--", "-H", "0.0.0.0"]
