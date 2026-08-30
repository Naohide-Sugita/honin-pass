import { expect, test } from "@playwright/test";
import {
  adminSessionDetail,
  createSession,
  evidencePath,
  saveJson,
  seedStore,
} from "./helpers";

const ID = "T-02";

// 本人確認失敗で会員が作成されない
test(`${ID} 本人確認失敗では会員が作成されない`, async ({ page, request }) => {
  const storeId = await seedStore(request);
  const { token, sessionId } = await createSession(request, storeId, {
    required: ["name", "birth_date", "address"],
  });

  await page.goto(`/r/${token}`);
  await page.getByRole("button", { name: "同意して本人確認へ進む" }).click();
  await page.getByRole("button", { name: "本人確認を失敗させる" }).click();

  await expect(page.getByText("本人確認に失敗しました")).toBeVisible();
  await page.screenshot({ path: evidencePath(ID, "user-failed.png"), fullPage: true });

  const detail = await adminSessionDetail(request, sessionId);
  expect(detail.status).toBe("VERIFICATION_FAILED");
  expect(detail.member).toBeNull();
  const events = detail.audit_logs.map((l: any) => l.event_type);
  expect(events).toContain("VERIFICATION_FAILED");
  expect(events).not.toContain("MEMBER_CREATED");
  expect(events).not.toContain("REGISTRATION_COMPLETED");
  saveJson(ID, "admin-session-detail.json", detail);
});
