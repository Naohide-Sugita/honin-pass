import { expect, test } from "@playwright/test";
import {
  adminSessionDetail,
  createSession,
  evidencePath,
  saveJson,
  seedStore,
  useAdminKey,
} from "./helpers";

const ID = "T-05";

// 年齢確認：店舗側に生年月日を表示せず、20歳以上の PASS/FAIL と証跡だけを扱う
test(`${ID} 年齢確認は生年月日を出さず PASS/FAIL のみ`, async ({ page, request }) => {
  const storeId = await seedStore(request);
  const { token, sessionId } = await createSession(request, storeId, {
    required: ["age_over_20"],
    purpose: "酒類提供時の年齢確認",
  });

  await useAdminKey(page);

  await page.goto(`/r/${token}`);
  await expect(page.getByText("✓ 20歳以上であること")).toBeVisible();
  await page.getByRole("button", { name: "同意して本人確認へ進む" }).click();

  await page.getByRole("button", { name: "20歳以上として実行" }).click();
  await expect(page.getByText("年齢確認が完了しました")).toBeVisible();
  await expect(page.getByText("適合", { exact: true })).toBeVisible();
  await expect(
    page.getByText("生年月日は店舗へ提供されていません。"),
  ).toBeVisible();
  await page.screenshot({ path: evidencePath(ID, "user-age-result.png"), fullPage: true });

  // 管理画面：生年月日の値が出ていないこと
  await page.goto(`/admin/sessions/${sessionId}`);
  await expect(page.getByText("AGE_OVER_20")).toBeVisible();
  await expect(page.getByText("PASS", { exact: true })).toBeVisible();
  await expect(page.getByText("会員は作成されていません", { exact: false })).toBeVisible();
  await expect(page.getByText("1990-01-01")).toHaveCount(0);
  await page.screenshot({ path: evidencePath(ID, "admin-session-detail.png"), fullPage: true });

  const detail = await adminSessionDetail(request, sessionId);
  expect(detail.status).toBe("COMPLETED");
  expect(detail.member).toBeNull();
  const completed = detail.audit_logs.find(
    (l: any) => l.event_type === "REGISTRATION_COMPLETED",
  );
  expect(completed.required_condition).toBe("AGE_OVER_20");
  expect(completed.result).toBe("PASS");
  expect(JSON.stringify(detail)).not.toContain("1990-01-01");
  saveJson(ID, "admin-session-detail.json", detail);
});
