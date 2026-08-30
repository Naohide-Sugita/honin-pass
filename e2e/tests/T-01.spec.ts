import { expect, test } from "@playwright/test";
import {
  adminSessionDetail,
  apiConsent,
  createSession,
  evidencePath,
  saveJson,
  seedStore,
  useAdminKey,
} from "./helpers";

const ID = "T-01";

// 正常系：セッション作成 → QR の URL → 同意 → Mock 成功 → 完了画面 →
// 管理画面で登録済み → 監査ログが一連で残る
test(`${ID} 会員登録の正常系`, async ({ page, request }) => {
  const storeId = await seedStore(request);
  const { token, sessionId } = await createSession(request, storeId, {
    required: ["name", "birth_date", "address"],
    purpose: "会員登録および本人確認",
  });

  await useAdminKey(page);

  // ユーザー：同意画面
  await page.goto(`/r/${token}`);
  await expect(
    page.getByText("本人パスデモ株式会社 へ、以下の情報を提供します"),
  ).toBeVisible();
  await expect(page.getByText("✓ 氏名")).toBeVisible();
  await expect(page.getByText("✓ 生年月日")).toBeVisible();
  await expect(page.getByText("✓ 住所")).toBeVisible();

  // 同意 → 本人確認（デモ）
  await page.getByRole("button", { name: "同意して本人確認へ進む" }).click();
  await expect(page.getByText("公的IDによる本人確認（デモ）")).toBeVisible();

  // 本人確認を成功させる → 完了画面
  await page.getByRole("button", { name: "本人確認を成功させる" }).click();
  await expect(page.getByText("本人確認と会員登録が完了しました")).toBeVisible();
  await expect(page.getByText("住所・生年月日・氏名")).toBeVisible();
  await page.screenshot({ path: evidencePath(ID, "user-completion.png"), fullPage: true });

  // 管理画面：セッション詳細
  await page.goto(`/admin/sessions/${sessionId}`);
  await expect(page.getByText("COMPLETED", { exact: true })).toBeVisible();
  await expect(page.getByText("山田 太郎")).toBeVisible();
  await expect(
    page.getByRole("cell", { name: "MEMBER_CREATED" }),
  ).toBeVisible();
  await expect(
    page.getByRole("cell", { name: "REGISTRATION_COMPLETED" }),
  ).toBeVisible();
  await page.screenshot({ path: evidencePath(ID, "admin-session-detail.png"), fullPage: true });

  // API で最終状態を確認し証跡へ
  const detail = await adminSessionDetail(request, sessionId);
  expect(detail.status).toBe("COMPLETED");
  expect(detail.member.name).toBe("山田 太郎");
  expect(detail.member.address).toBe("東京都渋谷区デモ1-2-3");
  const events = detail.audit_logs.map((l: any) => l.event_type);
  for (const e of [
    "SESSION_CREATED",
    "SESSION_OPENED",
    "CONSENT_ACCEPTED",
    "VERIFICATION_STARTED",
    "VERIFICATION_SUCCEEDED",
    "MEMBER_CREATED",
    "REGISTRATION_COMPLETED",
  ]) {
    expect(events).toContain(e);
  }
  expect(events[0]).toBe("SESSION_CREATED");
  expect(events[events.length - 1]).toBe("REGISTRATION_COMPLETED");
  saveJson(ID, "admin-session-detail.json", detail);
});
