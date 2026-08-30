import fs from "node:fs";
import path from "node:path";
import type { APIRequestContext, Page } from "@playwright/test";

export const API = process.env.API_BASE_URL ?? "http://localhost:8000";
export const ADMIN_KEY = process.env.ADMIN_API_KEY ?? "dev-admin-key";
export const EVIDENCE_DIR = path.resolve(__dirname, "../../evidence");

export function evidencePath(testId: string, file: string): string {
  const dir = path.join(EVIDENCE_DIR, testId);
  fs.mkdirSync(dir, { recursive: true });
  return path.join(dir, file);
}

export function saveJson(testId: string, file: string, data: unknown): void {
  fs.writeFileSync(evidencePath(testId, file), JSON.stringify(data, null, 2));
}

export async function seedStore(request: APIRequestContext): Promise<string> {
  const res = await request.post(`${API}/api/v1/mock/seed`);
  const body = await res.json();
  return body.stores[0].store_id;
}

export async function createSession(
  request: APIRequestContext,
  storeId: string,
  opts: { required: string[]; purpose?: string; expiresIn?: number },
): Promise<{ token: string; sessionId: string }> {
  const res = await request.post(`${API}/api/v1/registration-sessions`, {
    data: {
      store_id: storeId,
      purpose: opts.purpose ?? "結合テスト",
      required_attributes: opts.required,
      expires_in_seconds: opts.expiresIn ?? 600,
    },
  });
  const b = await res.json();
  return { token: b.public_token, sessionId: b.session_id };
}

export async function apiConsent(
  request: APIRequestContext,
  token: string,
  attributes: string[],
): Promise<void> {
  await request.get(`${API}/api/v1/public/registration-sessions/${token}`);
  const res = await request.post(
    `${API}/api/v1/public/registration-sessions/${token}/consents`,
    { data: { accepted: true, attributes } },
  );
  if (!res.ok()) throw new Error(`consent failed: ${res.status()}`);
}

export async function adminSessionDetail(
  request: APIRequestContext,
  sessionId: string,
): Promise<any> {
  const res = await request.get(
    `${API}/api/v1/admin/registration-sessions/${sessionId}`,
    { headers: { "X-Admin-Key": ADMIN_KEY } },
  );
  return res.json();
}

/** 管理画面をキー設定済みで開けるようにする */
export async function useAdminKey(page: Page): Promise<void> {
  await page.addInitScript((key) => {
    try {
      localStorage.setItem("honin_admin_key", key);
    } catch {
      /* noop */
    }
  }, ADMIN_KEY);
}
