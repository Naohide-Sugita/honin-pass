# テスト仕様・実施結果 — 本人パス

## 1. テスト全体像

テストは 2 層に分ける。

| 層 | 目的 | ツール | 対象 | 件数 | 実行方法 |
|---|---|---|---|---|---|
| 単体テスト | 関数・API 単位の正常系 / 異常系 | pytest | `backend/app/` の services / api | 47 | `cd backend; .\.venv\Scripts\python.exe -m pytest`（要: `docker compose` の postgres 起動） |
| 結合テスト | 画面から DB・監査ログまでの通し | Playwright | フロント + API + PostgreSQL | 5（`T-01`〜`T-05`） | `cd e2e; npx playwright test`（要: `docker compose up`） |

- 単体テストは `honin_pass_test` データベースを自動作成し、テストごとにトランザクションを rollback する（データを残さない）。
- 結合テストは `docker compose` の実データベースに対して実行する。各テストは `POST /api/v1/mock/seed`（開発環境限定）でデモ用の店舗を用意してから開始する。
- 外部 PF へは接続しない。`MockJpkiProviderAdapter` と Mock 完了 API で「本人確認成功 / 失敗」を疑似的に与える。

### 単体テストの観点（pytest）

| ファイル | 主な観点 |
|---|---|
| `tests/test_sessions.py` | セッション作成成功 / 未知の店舗 404 / 不正な属性コード 422 / 公開取得で `CREATED`→`OPENED` 遷移 / 取得の冪等性 / 期限切れ 410 / 内部 ID 非露出 / QR は有効な PNG |
| `tests/test_consent.py` | 同意保存と snapshot / 不同意で `CANCELLED`（個人情報なし）/ 要求外属性の拒否 / 部分同意の許可 / 二重同意 409 / 期限切れ 410 |
| `tests/test_verification.py` | 本人確認開始（`CONSENTED` 必須）/ Mock 成功・失敗 / callback 二重送信の冪等性 / provider-callback 経由 |
| `tests/test_registration.py` | 属性フィルタリング（PF ∩ 同意 ∩ 要求）/ 最小開示（同意外の住所を保存しない）/ 年齢確認モード PASS・FAIL / birth_date 欠落で登録失敗 / 不正日付で rollback / 冪等（会員を重複作成しない）/ 完了後の公開取得で結果を返す |
| `tests/test_admin.py` | 管理 API はキー必須（401）/ 公開デモ（`APP_ENV=demo`）はキー無しで参照可・`production` はキー必須 / 一覧・詳細 / 会員一覧 / 監査ログの絞り込み / 年齢確認セッションで生年月日を返さない / デモデータ reset はキー必須かつ `local` 限定 |

---

## 2. テストケース・実施結果（結合テスト）

証跡は [`evidence/`](../evidence/) にテスト ID ごとのディレクトリで保存する。
`user-*.png` はユーザー画面、`admin-*.png` は管理画面、`admin-session-detail.json` は管理 API のセッション詳細レスポンス。

### T-01 会員登録の正常系

- **テスト内容**：店頭 QR から入り、同意 → 本人確認成功 → 完了画面 → 管理画面で会員登録済み → 監査ログが一連で残ることを確認する。
- **入力・前提条件**：要求属性 = 氏名・生年月日・住所。同意はすべての属性。Mock PF は氏名・生年月日・住所を返す。
- **テスト方法**：`POST /registration-sessions` でセッション作成 → 登録 URL を開く → 「同意して本人確認へ進む」→「本人確認を成功させる」→ 管理画面のセッション詳細を開く → 管理 API で最終状態を確認。
- **期待結果**：完了画面に「本人確認と会員登録が完了しました」と提供した情報が表示される。セッション `status = COMPLETED`。`members` に氏名・生年月日・住所が登録される。監査ログが `SESSION_CREATED` から `REGISTRATION_COMPLETED` まで並ぶ。
- **実際の結果**：期待どおり。`member.name = 山田 太郎`、`member.address = 東京都渋谷区デモ1-2-3`。監査ログ 7 種を確認。
- **判定**：`OK`
- **証跡**：`evidence/T-01/`（`user-completion.png` / `admin-session-detail.png` / `admin-session-detail.json`）

### T-02 本人確認失敗では会員が作成されない

- **テスト内容**：本人確認が失敗したとき、会員が作成されないことを確認する。
- **入力・前提条件**：要求属性 = 氏名・生年月日・住所。同意後に「本人確認を失敗させる」を選ぶ。
- **テスト方法**：登録 URL を開く → 同意 →「本人確認を失敗させる」→ 管理 API でセッション詳細を確認。
- **期待結果**：画面に「本人確認に失敗しました」。セッション `status = VERIFICATION_FAILED`。`members` にレコードが作られない。監査ログに `VERIFICATION_FAILED` があり、`MEMBER_CREATED` / `REGISTRATION_COMPLETED` は無い。
- **実際の結果**：期待どおり。`member` は `null`。
- **判定**：`OK`
- **証跡**：`evidence/T-02/`（`user-failed.png` / `admin-session-detail.json`）

### T-03 期限切れ QR からは同意へ進めない

- **テスト内容**：有効期限の切れた QR からは同意画面へ進めないことを確認する。
- **入力・前提条件**：`expires_in_seconds = 1` でセッションを作成し、2.5 秒待ってから開く。
- **テスト方法**：セッション作成 → 待機 → 登録 URL を開く → 管理 API で確認。
- **期待結果**：画面に「このQRは期限切れです」。同意ボタンが表示されない。セッション `status = EXPIRED`。`consent` は無い。監査ログに `SESSION_EXPIRED`。
- **実際の結果**：期待どおり。
- **判定**：`OK`
- **証跡**：`evidence/T-03/`（`user-expired.png` / `admin-session-detail.json`）

### T-04 同意していない属性は会員 DB に入らない（最小開示）

- **テスト内容**：企業が氏名・生年月日・住所を要求し、PF も住所まで返すが、ユーザーの同意が氏名・生年月日のみのとき、`members` に住所が入らないことを確認する。
- **入力・前提条件**：要求属性 = 氏名・生年月日・住所。同意 = 氏名・生年月日（同意画面は一括同意のため、部分同意は API で実施）。Mock PF は氏名・生年月日・住所を返す。
- **テスト方法**：セッション作成 → API で氏名・生年月日のみ同意 → 登録 URL を開く →「本人確認を成功させる」→ 管理 API でセッション詳細を確認。
- **期待結果**：`member.name` と `member.birth_date` は登録される。`member.address` は `null`。`provided_to_company = [birth_date, name]`。PF が返した属性コードには住所も含まれる（＝取得はしたが企業へは渡していない）。
- **実際の結果**：期待どおり。`member.address = null`。
- **判定**：`OK`
- **証跡**：`evidence/T-04/`（`user-completion.png` / `admin-session-detail.json`）

### T-05 年齢確認は生年月日を出さず PASS/FAIL のみ

- **テスト内容**：年齢確認モードで、店舗側に生年月日を表示せず、20 歳以上の判定結果（PASS/FAIL）と証跡だけを扱うことを確認する。
- **入力・前提条件**：要求属性 = `age_over_20`。同意 = `age_over_20`。「20歳以上として実行」を選ぶ（Mock PF は 20 歳以上の生年月日を返す）。
- **テスト方法**：登録 URL を開く → 同意 →「20歳以上として実行」→ 完了画面 → 管理画面のセッション詳細 → 管理 API で確認。
- **期待結果**：完了画面に「年齢確認が完了しました／結果 適合／生年月日は店舗へ提供されていません」。セッション `status = COMPLETED`。`members` は作られない。監査ログの `REGISTRATION_COMPLETED` に `required_condition = AGE_OVER_20` / `result = PASS`。管理画面・管理 API のどこにも生年月日の値（`1990-01-01`）が現れない。
- **実際の結果**：期待どおり。管理 API レスポンスに生年月日の値は含まれない（属性コード `birth_date` のみ）。
- **判定**：`OK`
- **証跡**：`evidence/T-05/`（`user-age-result.png` / `admin-session-detail.png` / `admin-session-detail.json`）

---

## 3. 実施結果まとめ

| 区分 | 件数 | 結果 |
|---|---|---|
| 単体テスト（pytest） | 47 | 全 `pass` |
| 結合テスト（Playwright, `T-01`〜`T-05`） | 5 | 全 `OK` |

- MVP の受入基準のうち「同意した属性だけが企業会員 DB へ登録される」「PF 失敗時に会員登録されない」「QR 期限切れを再利用できない」「同一 callback を複数回でも会員が重複しない」「session 単位で監査ログを追跡できる」を、結合テストと証跡で確認した。
- 実行日：2026-08-30。
