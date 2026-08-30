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

export type PublicSession = {
  merchant_name: string;
  store_name: string;
  purpose: string;
  required_attributes: string[];
  status: string;
  expires_at: string;
};
