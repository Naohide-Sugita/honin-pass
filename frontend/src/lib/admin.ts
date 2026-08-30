import { API_BASE } from "./api";

const KEY = "honin_admin_key";

export const getAdminKey = (): string => {
  try {
    return localStorage.getItem(KEY) ?? "";
  } catch {
    return "";
  }
};

export const setAdminKey = (v: string): void => {
  try {
    localStorage.setItem(KEY, v);
  } catch {
    /* private mode etc. */
  }
};

export class AdminUnauthorized extends Error {}

export async function adminFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}/api/v1/admin${path}`, {
    headers: { "X-Admin-Key": getAdminKey() },
  });
  if (res.status === 401) throw new AdminUnauthorized();
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json() as Promise<T>;
}

export const shortId = (id: string) => id.slice(0, 8);
export const fmt = (iso: string | null | undefined) =>
  iso ? new Date(iso).toLocaleString("ja-JP") : "";
