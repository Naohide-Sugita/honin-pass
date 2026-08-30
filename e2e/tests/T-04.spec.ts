import { expect, test } from "@playwright/test";
import {
  adminSessionDetail,
  apiConsent,
  createSession,
  evidencePath,
  saveJson,
  seedStore,
} from "./helpers";

const ID = "T-04";

// 最小開示：企業は氏名・生年月日・住所を要求、同意は氏名・生年月日のみ。
// PF が住所まで返しても members に住所が入らない。
// （UI の同意画面は一括同意のため、部分同意は API 経由で行い、以降の画面操作は UI で実施）
test(`${ID} 同意していない属性は会員 DB に入らない`, async ({ page, request }) => {
  const storeId = await seedStore(request);
  const { token, sessionId } = await createSession(request, storeId, {
    required: ["name", "birth_date", "address"],
  });

  await apiConsent(request, token, ["name", "birth_date"]); // 住所は同意しない

  await page.goto(`/r/${token}`);
  await expect(page.getByText("公的IDによる本人確認（デモ）")).toBeVisible();
  await page.getByRole("button", { name: "本人確認を成功させる" }).click();
  await expect(page.getByText("本人確認と会員登録が完了しました")).toBeVisible();
  await page.screenshot({ path: evidencePath(ID, "user-completion.png"), fullPage: true });

  const detail = await adminSessionDetail(request, sessionId);
  expect(detail.status).toBe("COMPLETED");
  expect(detail.member.name).toBe("山田 太郎");
  expect(detail.member.birth_date).toBe("1990-01-01");
  expect(detail.member.address).toBeNull(); // ← 最小開示
  expect(detail.provided_to_company.sort()).toEqual(["birth_date", "name"]);
  // PF は住所も返しているが、企業へは渡っていない
  expect(detail.verification.verified_attribute_codes.sort()).toEqual([
    "address",
    "birth_date",
    "name",
  ]);
  saveJson(ID, "admin-session-detail.json", detail);
});
