# 本人パス（Honin Pass）

> 本プロジェクトは実 JPKI へ接続するものではなく、公的個人認証サービス（JPKI）／プラットフォーム事業者（PF）から検証済み本人情報を受け取る想定で、本人同意・属性制御・企業会員 DB 連携・監査ログまでを実装した MVP です。

公的に本人確認された本人情報を、本人の同意のもと、必要な企業へ・必要な分だけ・安全につなぐ「本人情報連携サービス」。
店頭 QR を入口に、ユーザーが提供先・目的・属性を確認して同意すると、検証済みの本人情報が企業の会員データへ登録され、本人確認の履歴（監査ログ）が残る。

プロダクト価値：**持たない／書かない／変更しない／見せすぎない**。

## プレゼン資料

サービスの狙いを 3 ページにまとめたピッチ資料。

**▶ [スライドで見る](https://naohide-sugita.github.io/honin-pass/pitch/)**（横送り・矢印キー / スワイプ対応。GitHub Pages）

[![本人パス ピッチ資料（1 ページ目）](pitch/slide-1.png)](https://naohide-sugita.github.io/honin-pass/pitch/)

- PDF（オフライン用）: [`pitch/honin-pass-pitch.pdf`](pitch/honin-pass-pitch.pdf)（3 ページ・16:9）
- 各ページ画像: [1 ページ目](pitch/slide-1.png)／[2 ページ目](pitch/slide-2.png)／[3 ページ目](pitch/slide-3.png)

構成：1) 利用者の困りごと　2) 企業の困りごと　3) 本人パスと、バックエンドのデータの流れ（マイナンバーカードの公的個人認証〈発行・失効管理は J-LIS〉 → JPKI の署名検証者〈プラットフォーム事業者〉 → 本人パス〈本人の同意で最小化〉 → 店舗・企業の会員 DB）。3 ページ目にデモへの QR も掲載。

### 動作デモ（GCP Cloud Run + Neon）

| | URL |
|---|---|
| デモトップ | https://honin-pass-web-676633393289.asia-northeast1.run.app |
| カラオケ店の会員登録シナリオ | https://honin-pass-web-676633393289.asia-northeast1.run.app/demo/karaoke |
| 管理画面（閲覧のみ・キー不要） | https://honin-pass-web-676633393289.asia-northeast1.run.app/admin/sessions |
| API（OpenAPI ドキュメント） | https://honin-pass-api-676633393289.asia-northeast1.run.app/docs |

**カラオケ店シナリオ**：架空の「カラオケ ミライ」会員登録ページ →「本人確認を実施」→ 本人パスの同意・本人確認（提供先として「カラオケ ミライ」を表示）→ 完了すると自動でカラオケ店のマイページへ戻り、登録された会員情報（氏名・生年月日・住所・本人確認済み）が表示される。

`APP_ENV=demo` のため Mock PF（本人確認の擬似完了）が有効。

> **管理画面について**：公開デモ（`APP_ENV=demo`）は、扱うデータがすべて**合成（架空）データ**（例：山田 太郎）で参照専用のため、**管理キーなし**で登録セッション・会員・監査ログを閲覧できる。ローカル・本番（`local` / `production`）は `X-Admin-Key` 必須で、実運用では **OIDC（社内 IdP）認証**へ差し替える前提。

---

## 想定シナリオ

### 業務背景

- 支払いはスマホで完結しても、会員登録・契約・年齢確認では免許証やマイナンバーカードの提示を求められる。
- 氏名・住所・生年月日などを企業ごとに何度も入力し、そのあと身分証で照合する二重作業が発生する。
- 引越し・改姓のあと、契約先ごとに登録情報を直す必要がある。

### 業務課題

- **利用者**：本人確認のためだけに物理カードを持ち歩く／同じ情報を何度も書く／目的に不要な情報まで見せてしまう。
- **企業**：手入力の誤り・表記ゆれ、身分証の目視照合、CRM への転記コスト。必要以上の個人情報を保持するリスク。

### 解決方法

店頭の QR を入口に、利用者が「誰へ・何の目的で・どの情報を渡すか」を確認して同意すると、公的に検証済みの本人情報が企業の会員 DB へ連携され、本人確認の履歴が残る。目的に不要な属性は企業へ渡さない。

---

## 処理概要

```mermaid
flowchart TD
    A["店舗が登録セッションを作成"] --> B["QR を表示"]
    B --> C["ユーザーがスマホで QR を読む"]
    C --> D["提供先・利用目的・提供項目を確認"]
    D --> E{"同意するか"}
    E -- "いいえ" --> F["キャンセル（個人情報は取得しない）"]
    E -- "はい" --> G["Mock JPKI / PF で本人確認"]
    G --> H{"本人確認成功か"}
    H -- "いいえ" --> I["本人確認失敗（会員登録しない）"]
    H -- "はい" --> J["検証済み属性を受け取る"]
    J --> K["PF 取得 ∩ 同意 ∩ 企業要求 で絞り込み"]
    K --> L["企業の会員 DB へ登録（1 トランザクション）"]
    L --> M["監査ログを保存"]
    M --> N["完了画面 / 管理画面で確認"]
```

企業へ連携してよいのは
**「PF から取得した属性 ∩ 利用者が同意した属性 ∩ 企業が要求した属性」だけ**。

同じ基盤で **年齢確認モード**（要求属性 = `age_over_20`）に切り替えると、会員は作らず「20 歳以上か」の PASS / FAIL と証跡だけを店舗側へ残す。生年月日は店舗側に渡さない。

---

## スコープ

### 実装対象

1. 店舗用の登録セッション作成と QR 発行（QR に個人情報は載せない）
2. ユーザー向け同意画面（提供先・利用目的・提供属性の表示と同意）
3. JPKI / PF 事業者の Mock（実接続なし。本人確認成功／失敗と検証済み属性の返却を疑似再現）
4. 本人パス連携 API（属性の絞り込み、会員登録、年齢判定、監査ログ）
5. 店舗・企業向け管理画面（登録セッション一覧・詳細／会員一覧／監査ログ）
6. 監査ログ（誰が・どの店舗で・どの目的に・何を提供し・どう完了したか）

### 対象外

実 JPKI 接続 / マイナンバーカード・NFC 読み取り / mdoc 実装 / 実 PF 事業者 API 接続 /
住所・氏名変更の自動同期 / 同意撤回ポータル / 複数企業横断の本番マルチテナント /
「20 歳以上 = YES」の暗号学的証明 / 本番レベルの課金・契約管理・法令対応。

### 延期・縮小した項目

- 最小開示：企業が必要属性のみ指定。判定結果のみを扱う方式の検証（一部を本 MVP で再現）。
- 最新情報同期：JPKI 最新 4 情報提供サービスと接続し、住所・氏名変更を企業 CRM へ反映。
- 利用者側の同意管理：提供先・日時・項目・同意状態をユーザー側から確認／停止。

---

## 詳細資料

| 資料 | 内容 |
|---|---|
| [`docs/implementation-design.md`](docs/implementation-design.md) | 処理フロー／画面設計／セッション状態遷移／API 仕様／データ検証仕様／エラー仕様／監査ログ仕様／データモデル（ER 図） |
| [`docs/test-spec-results.md`](docs/test-spec-results.md) | 単体・結合テストの全体像、テストケースと実施結果（`T-01`〜`T-05`）、まとめ |
| [`evidence/`](evidence/) | 結合テストの証跡（テスト ID ごとのスクリーンショットと API レスポンス） |

---

## 使用技術

| 領域 | 採用 |
|---|---|
| フロントエンド | Next.js（App Router）+ TypeScript |
| バックエンド | FastAPI + Python 3.12 |
| データベース | PostgreSQL 17 |
| ORM / マイグレーション | SQLAlchemy 2.0 + Alembic |
| QR 生成 | segno（登録 URL のみエンコード） |
| テスト | pytest（単体）／ Playwright（結合） |
| ローカル環境 | Docker Compose（frontend / api / postgres） |
| デプロイ想定 | GCP Cloud Run（frontend / api）+ Neon（PostgreSQL）+ Secret Manager + Cloud Logging（すべて無料枠を想定） |

---

## 完了条件

次の一連の流れが E2E で動けば MVP は完成とする。

> 店頭 QR から入り、ユーザーが情報提供に同意すると、JPKI/PF から検証済み情報が返った想定で店舗 DB に登録され、本人確認履歴（監査ログ）まで残る。

**達成状況（2026-08-30 時点）**：会員登録フロー・年齢確認フローともに、ユーザー画面から DB・監査ログ・管理画面まで通しで動作。単体テスト 47 件・結合テスト 5 件（`T-01`〜`T-05`）がすべて成功。詳細は [`docs/test-spec-results.md`](docs/test-spec-results.md)。

---

## 実行方法

### 前提

- Docker Desktop（Docker Compose v2）
- Node.js 20 以上（結合テストを動かす場合）

### 起動

```bash
docker compose up --build
```

- ユーザー画面 / 管理画面: <http://localhost:3000>
- API（OpenAPI ドキュメント）: <http://localhost:8000/docs>
- 初回のみ、デモ用の店舗データを投入する:

```bash
docker compose run --rm api python -m app.seed
```

### 動かしてみる

1. <http://localhost:8000/docs> の `POST /api/v1/registration-sessions` に、`store_id`（seed で作られた店舗の ID）と `required_attributes`（例 `["name","birth_date","address"]`）を指定して実行。
2. レスポンスの `registration_url` をブラウザで開く。
3. 「同意して本人確認へ進む」→「本人確認を成功させる」で完了画面まで進む。
4. 管理画面 <http://localhost:3000/admin> で管理キー（既定 `dev-admin-key`）を設定すると、登録セッション・会員・監査ログを確認できる。

`required_attributes` を `["age_over_20"]` にすると年齢確認モードになる。

### 単体テスト（backend）

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
cp .env.example .env
.\.venv\Scripts\python.exe -m pytest
```

（`docker compose` の postgres が起動していること。テスト用 DB `honin_pass_test` は自動作成される）

### 結合テスト（Playwright, `T-01`〜`T-05`）

```bash
cd e2e
npm install
npx playwright install chromium   # 初回のみ
npx playwright test
```

（`docker compose up` でスタックが起動していること。証跡は `evidence/<テストID>/` に出力される）

---

## デプロイ（GCP Cloud Run + Neon）

動作デモを公開する手順。無料枠内（$0）を想定。実 JPKI が無いため、デプロイ環境でも Mock PF を有効にする（`APP_ENV=demo`）。

### 前提

- Google Cloud アカウント（請求先アカウントの紐付けが必要。無料枠内なら課金されない）
- `gcloud` CLI、Docker
- Neon アカウント（無料）

### 1. Neon で PostgreSQL を用意

[neon.tech](https://neon.tech) でプロジェクトを作成し、接続文字列（**直接接続**の方）を控える。
例：`postgresql://user:pass@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require`

### 2. GCP を準備

```bash
gcloud auth login
gcloud config set project <PROJECT_ID>
gcloud services enable run.googleapis.com artifactregistry.googleapis.com
gcloud artifacts repositories create honin-pass --repository-format=docker --location=asia-northeast1
gcloud auth configure-docker asia-northeast1-docker.pkg.dev
```

### 3. API をデプロイ（先に）

```bash
REPO=asia-northeast1-docker.pkg.dev/<PROJECT_ID>/honin-pass
docker build -f backend/Dockerfile.prod -t $REPO/api:latest backend
docker push $REPO/api:latest
gcloud run deploy honin-pass-api --image $REPO/api:latest --region asia-northeast1 --allow-unauthenticated --set-env-vars "APP_ENV=demo,DATABASE_URL=<Neon の接続文字列>,ADMIN_API_KEY=<ランダムな文字列>"
```

表示された **Service URL**（例 `https://honin-pass-api-xxxx.a.run.app`）を控える。

### 4. フロントをデプロイ（API URL をビルド時に埋め込む）

```bash
docker build -f frontend/Dockerfile.prod --build-arg NEXT_PUBLIC_API_BASE_URL=<API の Service URL> -t $REPO/web:latest frontend
docker push $REPO/web:latest
gcloud run deploy honin-pass-web --image $REPO/web:latest --region asia-northeast1 --allow-unauthenticated
```

フロントの **Service URL**（例 `https://honin-pass-web-yyyy.a.run.app`）を控える。

### 5. API に CORS / 登録 URL の基底を設定（環境変数のみ更新、再ビルド不要）

```bash
gcloud run services update honin-pass-api --region asia-northeast1 --update-env-vars "PUBLIC_BASE_URL=<フロントの Service URL>,CORS_ORIGINS=<フロントの Service URL>"
```

### 6. 確認

```bash
curl -X POST <API の Service URL>/api/v1/mock/seed   # デモ店舗を投入（初回のみ）
```

- フロント：`<フロントの Service URL>` をスマホで開く
- API ドキュメント：`<API の Service URL>/docs`、稼働確認：`<API の Service URL>/api/v1/healthz`
- 管理画面：`<フロントの Service URL>/admin`（管理キーは手順 3 で設定した `ADMIN_API_KEY`）

> Cloud Run は `/healthz` を基盤側で予約しているため、公開環境では `/api/v1/healthz` を使う。

### 補足

- `alembic upgrade head` は API コンテナの起動時に自動実行される。
- 認証情報を環境変数で渡す簡易版。より厳密には Secret Manager（`gcloud run ... --set-secrets`）を使う。
- Neon はアイドルで自動停止するため、久しぶりの初回アクセスは数秒待つ。
- 本番運用では `APP_ENV=production` にして Mock PF を無効化し、実 PF Adapter を実装する。

---

## ライセンス

MIT License（[`LICENSE`](LICENSE)）
