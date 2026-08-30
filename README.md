# 本人パス（Honin Pass）

> 本プロジェクトは実 JPKI へ接続するものではなく、公的個人認証サービス（JPKI）／プラットフォーム事業者（PF）から検証済み本人情報を受け取る想定で、本人同意・属性制御・企業会員 DB 連携・監査ログまでを実装した MVP です。

公的に本人確認された本人情報を、本人の同意のもと、必要な企業へ・必要な分だけ・安全につなぐ「本人情報連携サービス」。
店頭 QR を入口に、ユーザーが提供先・目的・属性を確認して同意すると、検証済みの本人情報が企業の会員データへ登録され、本人確認の履歴（監査ログ）が残る。

プロダクト価値：**持たない／書かない／変更しない／見せすぎない**。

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

**達成状況（2026-08-30 時点）**：会員登録フロー・年齢確認フローともに、ユーザー画面から DB・監査ログ・管理画面まで通しで動作。単体テスト 41 件・結合テスト 5 件（`T-01`〜`T-05`）がすべて成功。詳細は [`docs/test-spec-results.md`](docs/test-spec-results.md)。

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

## ライセンス

MIT License（[`LICENSE`](LICENSE)）
