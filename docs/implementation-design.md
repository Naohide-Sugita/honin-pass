# 実装設計書 — 本人パス

本書は本人パス MVP の実装内容をまとめたものです。実装と一致させることを優先し、将来構想は「対象外」として区別します。

- 全体像・スコープ・実行方法：[`README.md`](../README.md)
- テストの仕様と結果：[`docs/test-spec-results.md`](test-spec-results.md)

---

## 1. 処理フロー

### 1.1 全体（店頭会員登録）

```mermaid
flowchart TD
    A["店舗: 登録セッション作成 (POST /registration-sessions)"] --> B["QR / registration_url を表示"]
    B --> C["ユーザー: registration_url を開く (GET /public/.../{token})"]
    C -->|CREATED→OPENED| D["同意画面: 提供先・目的・要求属性を表示"]
    D --> E{"同意"}
    E -->|不同意| E1["POST consents accepted=false → CANCELLED"]
    E -->|同意| F["POST consents accepted=true → CONSENTED"]
    F --> G["POST verifications → VERIFYING / verification(PENDING)"]
    G --> H["Mock PF 完了 (POST /mock/pf/verifications/{id}/complete)"]
    H -->|FAILED| H1["VERIFICATION_FAILED（会員登録しない）"]
    H -->|SUCCESS| I["検証結果を正規化 (VerificationResult)"]
    I --> J["1 トランザクション: 検証済み属性保存 → 属性絞り込み → 会員登録 / 年齢判定 → COMPLETED"]
    J -->|失敗| J1["rollback → REGISTRATION_FAILED"]
    J -->|成功| K["完了画面 / 管理画面で確認"]
```

### 1.2 属性の絞り込み（R-01）

会員登録モードで企業の会員データへ入れる属性は、次の積集合のみ。

```
allowed = (PF が返した属性) ∩ (ユーザーが同意した属性) ∩ (企業が要求した属性)
```

`allowed` に含まれない属性は `members` に保存せず（NULL のまま）、レスポンス・ログにも載せない。

### 1.3 年齢確認モード（R-02）

要求属性が `["age_over_20"]` のときは会員を作らない。PF が返した `birth_date` から満年齢を計算し、`20` 以上なら `PASS`、未満なら `FAIL`。結果は監査ログの `REGISTRATION_COMPLETED` に `required_condition = AGE_OVER_20` / `result = PASS|FAIL` として残す。生年月日の値はどこにも店舗可視の形で残さない。

---

## 2. 画面設計

Next.js（App Router）。ユーザー画面と管理画面を 1 プロジェクトで実装。

### 2.1 ユーザー：登録フロー `/r/[token]`

1 ページの多段フロー。セッションの状態に応じて表示を切り替える。

| ステップ | 表示 | 操作 |
|---|---|---|
| consent | 提供先（企業名 / 店舗名）、利用目的、提供する情報（要求属性の一覧） | 「同意して本人確認へ進む」/「キャンセル」 |
| verify（通常） | 「公的IDによる本人確認（デモ）」 | 「本人確認を成功させる」/「本人確認を失敗させる」 |
| verify（年齢確認） | 同上 | 「20歳以上として実行」/「20歳未満として実行」 |
| done（会員登録） | 「本人確認と会員登録が完了しました」、提供先・提供した情報・確認方法・確認日時 | － |
| done（年齢確認） | 「年齢確認が完了しました」、確認条件・結果（適合/適合しません）・確認方法・日時、「生年月日は店舗へ提供されていません」 | － |
| done（失敗） | 「本人確認に失敗しました」/「登録に失敗しました」 | － |
| cancelled | 「情報提供はキャンセルされました」 | － |
| error | 「このQRは期限切れです」等 | － |

同意画面は一括同意（要求属性すべてに同意）。部分同意は API では可能。

### 2.2 管理：`/admin`

| パス | 内容 |
|---|---|
| `/admin` | 管理キーの入力（ブラウザの localStorage に保存し、各リクエストの `X-Admin-Key` ヘッダで送信） |
| `/admin/sessions` | 登録セッション一覧（登録日時 / session / 店舗 / ステータス / 本人確認 / 会員 / 確認方式） |
| `/admin/sessions/[id]` | 詳細（セッション情報 / 同意（snapshot 含む）/ PF 検証（返却属性はコードのみ）/ 企業へ提供した属性 / 会員登録結果 / 監査ログ） |
| `/admin/members` | 会員一覧 |
| `/admin/audit-logs` | 監査ログ（新しい順・最大 100 件） |

---

## 3. セッション状態遷移

`registration_sessions.status`。

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> OPENED: GET /public/.../{token}（QR 読取）
    OPENED --> CONSENTED: POST consents accepted=true
    OPENED --> CANCELLED: POST consents accepted=false
    CONSENTED --> VERIFYING: POST verifications
    VERIFYING --> VERIFICATION_FAILED: Mock 完了 FAILED
    VERIFYING --> COMPLETED: Mock 完了 SUCCESS（検証済み属性保存→会員登録/年齢判定まで 1 トランザクション）
    VERIFYING --> REGISTRATION_FAILED: 上記トランザクションが失敗（rollback）
    CREATED --> EXPIRED: 期限切れの状態で GET
    OPENED --> EXPIRED: 期限切れの状態で GET
    COMPLETED --> [*]
```

- `VERIFIED` は上記トランザクション内の中間状態。正常系では確定前に `COMPLETED` まで進むため、休止状態としては観測されない。
- 遷移ルール
  - `COMPLETED` / `CANCELLED` / `EXPIRED` のセッションに対する同意・本人確認開始は `409` または `410`。
  - 同一セッションで会員登録を二重実行しない（`COMPLETED` / `REGISTRATION_FAILED` は再処理しない）。
  - Mock 完了 / provider-callback が重複しても結果が変わらないよう冪等（`verification.status` が `VERIFIED` / `FAILED` なら何もしない）。

---

## 4. API 仕様

ベースパス `/api/v1`。公開（`/public`）・店舗管理（`/registration-sessions`）・Mock（`/mock`、開発環境限定）・管理（`/admin`、`X-Admin-Key` 必須）・callback 境界（`/provider-callbacks`）を分ける。

| メソッド / パス | 用途 | 主な入力 | 主な出力 |
|---|---|---|---|
| `POST /registration-sessions` | 登録セッション作成（店舗管理） | `store_id` / `purpose` / `required_attributes` / `expires_in_seconds` | `session_id` / `public_token` / `registration_url` / `status` / `expires_at` |
| `GET /registration-sessions/{session_id}/qr` | 登録 URL のみをエンコードした QR（PNG） | － | `image/png` |
| `GET /public/registration-sessions/{public_token}` | ユーザー向けセッション取得 | － | 企業表示名 / 店舗表示名 / 利用目的 / 要求属性 / `status` / `expires_at` /（完了時）`result`。内部 ID は返さない。`CREATED` なら `OPENED` へ遷移 |
| `POST /public/registration-sessions/{public_token}/consents` | 同意登録 | `accepted` / `attributes` | `session_status` / `accepted` / `attributes` |
| `POST /public/registration-sessions/{public_token}/verifications` | 本人確認開始 | － | `verification_id` / `provider` / `status=PENDING` |
| `POST /mock/pf/verifications/{verification_id}/complete` | Mock PF 完了（開発環境限定） | `result=SUCCESS` + `subject_id` + `verified_attributes` / `result=FAILED` + `reason_code` | `verification_id` / `status` / `session_status` |
| `POST /mock/seed` | デモ用店舗の投入（開発環境限定・結合テスト用） | － | `merchant_id` / `stores[]` |
| `POST /provider-callbacks/{provider}` | 実 PF の callback 境界 | provider 固有ペイロード（`external_verification_id` を含む） | `verification_id` / `status` / `session_status` |
| `GET /admin/registration-sessions` | セッション一覧 | `limit` / `offset` | 一覧 |
| `GET /admin/registration-sessions/{session_id}` | セッション詳細 | － | セッション / 同意 / 検証 / `provided_to_company` / 会員 / 監査ログ |
| `GET /admin/members` / `GET /admin/members/{member_id}` | 会員一覧 / 詳細 | `limit` / `offset` | 会員 |
| `GET /admin/audit-logs` | 監査ログ | `session_id` / `limit` / `offset` | 監査ログ |

### 4.1 会員登録処理（本人確認成功後、1 トランザクション）

```
1. verification.status = VERIFIED、subject_id / verified_at を設定
2. verified_attributes を保存
3. VERIFICATION_SUCCEEDED を記録
4. モード別:
   - 会員登録: allowed = PF ∩ 同意 ∩ 要求 → members へ INSERT → MEMBER_CREATED
   - 年齢確認: birth_date から 20 歳以上を判定（members は作らない）
5. session.status = COMPLETED、completed_at を設定
6. REGISTRATION_COMPLETED を記録（会員登録は provided_attributes、年齢確認は required_condition / result）
COMMIT
```

途中で失敗した場合：rollback → 別トランザクションで `session.status = REGISTRATION_FAILED` ＋ `REGISTRATION_FAILED` を記録。

### 4.2 PF Adapter

アプリ本体（services / api）は特定 PF の API 仕様へ直接依存しない。

```
IdentityProviderAdapter
├─ start_verification(session_id, consented_attributes) -> external_verification_id
└─ normalize_callback(payload) -> VerificationResult

実装: MockJpkiProviderAdapter（provider 名 "mock_jpki_pf"）
将来: 実 PF 用 Adapter を get_provider() に追加
```

内部共通モデル `VerificationResult`：`provider` / `external_verification_id` / `status`（VERIFIED | FAILED）/ `subject_id` / `verified_at` / `verified_attributes` / `failure_reason_code`。

---

## 5. データ検証仕様

| ID | 対象 | ルール | 違反時 |
|---|---|---|---|
| SV-01 | セッション作成 | `store_id` の店舗が存在する | `404` |
| SV-02 | セッション作成 | `required_attributes` は `name` / `birth_date` / `address` / `age_over_20` のいずれか、1 件以上 | `422` |
| SV-03 | セッション作成 | `expires_in_seconds` は `1`〜`3600` | `422` |
| SV-04 | 公開取得・同意・本人確認開始 | `public_token` のセッションが存在する | `404` |
| SV-05 | 公開取得・同意・本人確認開始 | `CREATED` / `OPENED` のまま `expires_at` を過ぎていない（過ぎていれば `EXPIRED` へ遷移） | `410` |
| CV-01 | 同意 | `accepted=true` のとき `attributes` は 1 件以上 | `422` |
| CV-02 | 同意 | `attributes` は要求属性の部分集合 | `422` |
| CV-03 | 同意 | 同意がまだ無く、セッションが `OPENED` | `409` |
| VV-01 | 本人確認開始 | セッションが `CONSENTED` | `409` |
| VV-02 | 本人確認開始 | 本人確認がまだ開始されていない | `409` |
| VV-03 | Mock 完了 / callback | `verification` が存在する | `404` |
| VV-04 | Mock 完了 / callback | `verification` が終了状態（`VERIFIED` / `FAILED`）でない（終了状態なら冪等に現状返却） | － |
| RV-01 | 会員登録 | `birth_date` が同意・要求に含まれるとき、日付として解釈できる | rollback → `REGISTRATION_FAILED` |
| RV-02 | 年齢確認 | PF が `birth_date` を返している | rollback → `REGISTRATION_FAILED` |
| AV-01 | 管理 API | `X-Admin-Key` が設定値と一致（`ADMIN_API_KEY` 未設定時は常に不許可） | `401` |

---

## 6. エラー仕様

| ケース | 挙動 |
|---|---|
| QR 期限切れ | セッションを `EXPIRED` へ遷移し `SESSION_EXPIRED` を記録。公開取得・同意・本人確認開始は `410`（画面表示「このQRは期限切れです」） |
| ユーザーが同意しない | セッションを `CANCELLED`。個人情報は取得しない。`CONSENT_REJECTED` を記録 |
| 本人確認失敗 | `verification.status = FAILED`、セッションを `VERIFICATION_FAILED`。会員は作成しない。`VERIFICATION_FAILED` を記録 |
| Mock 完了 / callback の重複 | `verification.status` で冪等判定。属性・状態は変化しない |
| 同意外属性が PF から返る | 絞り込みで除外し、企業側（`members` / レスポンス / ログ）に載せない |
| 会員登録の失敗（不正な日付等） | transaction rollback → セッションを `REGISTRATION_FAILED` ＋ `REGISTRATION_FAILED` を記録 |
| 完了済み / 取消済みセッションでの同意・本人確認開始 | `409 Conflict` |
| 管理 API へキー無し / 不一致 | `401 Unauthorized` |

---

## 7. 監査ログ仕様

`audit_logs` は業務データとは分けた追記専用のイベントログ。`session_id` / `event_type` / `actor_type` / `occurred_at` で一連の処理を追跡できる。

| event_type | actor_type | 付随情報 |
|---|---|---|
| `SESSION_CREATED` | STORE | － |
| `SESSION_OPENED` | USER | － |
| `CONSENT_ACCEPTED` | USER | `provided_attributes = {attributes: 同意した属性}` |
| `CONSENT_REJECTED` | USER | － |
| `VERIFICATION_STARTED` | USER | `provider` |
| `VERIFICATION_SUCCEEDED` | PROVIDER | `provider` |
| `VERIFICATION_FAILED` | PROVIDER | `provider` / `result = reason_code` |
| `MEMBER_CREATED` | SYSTEM | `provider` / `provided_attributes = {attributes: 企業へ渡した属性}` |
| `REGISTRATION_COMPLETED` | SYSTEM | `provider` / `metadata = {verification_method: MOCK_JPKI_PF}` /（年齢確認）`required_condition = AGE_OVER_20` / `result = PASS\|FAIL` |
| `REGISTRATION_FAILED` | SYSTEM | `result = ERROR` / `metadata = {error, detail}` |
| `SESSION_EXPIRED` | SYSTEM | － |

---

## 8. データモデル

### 8.1 ER 図

```mermaid
erDiagram
    MERCHANTS ||--o{ STORES : has
    STORES ||--o{ REGISTRATION_SESSIONS : creates
    REGISTRATION_SESSIONS ||--o| CONSENTS : has
    REGISTRATION_SESSIONS ||--o| IDENTITY_VERIFICATIONS : has
    REGISTRATION_SESSIONS ||--o| MEMBERS : creates
    REGISTRATION_SESSIONS ||--o{ AUDIT_LOGS : generates
    MERCHANTS ||--o{ MEMBERS : owns
    CONSENTS ||--o{ CONSENT_ATTRIBUTES : includes
    IDENTITY_VERIFICATIONS ||--o{ VERIFIED_ATTRIBUTES : returns
```

### 8.2 テーブル

| テーブル | 主なカラム | 補足 |
|---|---|---|
| `merchants` | `id` PK / `name` / `status` / `created_at` | 連携先企業 |
| `stores` | `id` PK / `merchant_id` FK / `name` / `store_code` / `created_at` | 店舗 |
| `registration_sessions` | `id` PK / `public_token` UNIQUE / `store_id` FK / `purpose` / `required_attributes` JSONB / `status` / `expires_at` / `opened_at` / `completed_at` / `created_at` / `updated_at` | `public_token` は `secrets.token_urlsafe(32)` |
| `consents` | `id` PK / `session_id` FK UNIQUE / `accepted` / `consented_at` / `purpose_snapshot` / `recipient_snapshot` | 同意時点の目的・提供先を snapshot 保存 |
| `consent_attributes` | `id` PK / `consent_id` FK / `attribute_code` | `name` / `birth_date` / `address` / `age_over_20` |
| `identity_verifications` | `id` PK / `session_id` FK UNIQUE / `provider` / `external_verification_id` / `status` / `subject_id` / `verified_at` / `failure_reason_code` / `created_at` / `updated_at` | `status` は `PENDING` / `VERIFIED` / `FAILED` |
| `verified_attributes` | `id` PK / `verification_id` FK / `attribute_code` / `attribute_value` / `verified_at` | PF が返した生データ。管理 API は値を返さずコードのみ |
| `members` | `id` PK / `merchant_id` FK / `source_session_id` FK UNIQUE / `name` / `birth_date` / `address` / `identity_verified` / `identity_verified_at` / `created_at` | 同意・要求・検証の交差した属性のみ。未同意は NULL。年齢確認モードでは作らない |
| `audit_logs` | `id` PK / `session_id` FK / `event_type` / `actor_type` / `occurred_at` / `provider` / `required_condition` / `result` / `provided_attributes` JSONB / `metadata` JSONB | 追記専用 |

- 主キーは UUID（DB 側で `gen_random_uuid()`）。
- 状態・区分は `VARCHAR` で保存し、正準値はアプリ側の `StrEnum` で管理。
- スキーマ変更は Alembic マイグレーション（初回 `9a083dd14364_initial_schema`）。

### 8.3 属性コード

| コード | 意味 |
|---|---|
| `name` | 氏名 |
| `birth_date` | 生年月日 |
| `address` | 住所 |
| `age_over_20` | 20 歳以上であること（年齢確認モードの要求属性） |
