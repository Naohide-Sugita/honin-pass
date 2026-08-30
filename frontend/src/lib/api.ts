// 本人パス API の基底 URL。ブラウザから叩くのでホスト側のポートを指す。
export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

// 属性コード -> 画面表示ラベル
export const ATTRIBUTE_LABELS: Record<string, string> = {
  name: "氏名",
  birth_date: "生年月日",
  address: "住所",
  age_over_20: "20歳以上であること",
};

export type PublicSessionResult = {
  mode: "member_registration" | "age_verification";
  provided_attributes: string[];
  age_check_result: "PASS" | "FAIL" | null;
  verification_method: string;
  verified_at: string | null;
  failed: boolean;
};

export type PublicSession = {
  merchant_name: string;
  store_name: string;
  purpose: string;
  required_attributes: string[];
  status: string;
  expires_at: string;
  result: PublicSessionResult | null;
};

export const isAgeMode = (s: PublicSession | null) =>
  !!s && s.required_attributes.length === 1 &&
  s.required_attributes[0] === "age_over_20";

// Mock PF が返す想定のデモ用検証済み属性（実在人物ではない）。
// 同意内容に関わらず一式返し、企業へ渡す絞り込みはサーバ側で行う。
export const DEMO_VERIFIED_ATTRIBUTES: Record<string, string> = {
  name: "山田 太郎",
  birth_date: "1990-01-01",
  address: "東京都渋谷区デモ1-2-3",
};

// 年齢確認モードのデモ用生年月日
export const DEMO_BIRTH_DATE_ADULT = "1990-01-01";
export const DEMO_BIRTH_DATE_MINOR = "2015-01-01";

