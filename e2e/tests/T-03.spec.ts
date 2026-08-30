import { expect, test } from "@playwright/test";
import {
  adminSessionDetail,
  createSession,
  evidencePath,
  saveJson,
  seedStore,
} from "./helpers";

const ID = "T-03";

// 期限切れ QR から同意できない
test(`${ID} 期限切れ QR からは同意へ進めない`, async ({ page, request }) => {
  const storeId = await seedStore(request);
  const { token, sessionId } = await createSession(request, storeId, {
    required: ["name", "birth_date", "address"],
    expiresIn: 1,
  });

  await page.waitForTimeout(2500); // 期限切れを待つ

  await page.goto(`/r/${token}`);
  await expect(page.getByText("このQRは期限切れです")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "同意して本人確認へ進む" }),
  ).toHaveCount(0);
  await page.screenshot({ path: evidencePath(ID, "user-expired.png"), fullPage: true });

  const detail = await adminSessionDetail(request, sessionId);
  expect(detail.status).toBe("EXPIRED");
  expect(detail.consent).toBeNull();
  expect(detail.audit_logs.map((l: any) => l.event_type)).toContain(
    "SESSION_EXPIRED",
  );
  saveJson(ID, "admin-session-detail.json", detail);
});
