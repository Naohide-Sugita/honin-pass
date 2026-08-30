"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { API_BASE } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState("");

  const startDemo = async (mode: "member" | "age") => {
    setBusy(mode);
    setError("");
    try {
      const seed = await fetch(`${API_BASE}/api/v1/mock/seed`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      if (!seed.ok) throw new Error(`seed ${seed.status}`);
      const { stores } = await seed.json();

      const body =
        mode === "member"
          ? {
              store_id: stores[0].store_id,
              purpose: "会員登録および本人確認",
              required_attributes: ["name", "birth_date", "address"],
            }
          : {
              store_id: stores[0].store_id,
              purpose: "酒類提供時の年齢確認",
              required_attributes: ["age_over_20"],
            };

      const ses = await fetch(`${API_BASE}/api/v1/registration-sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!ses.ok) throw new Error(`session ${ses.status}`);
      const { public_token } = await ses.json();
      router.push(`/r/${public_token}`);
    } catch (e) {
      setError(`デモの開始に失敗しました（${String(e)}）`);
      setBusy(null);
    }
  };

  return (
    <main style={s.main}>
      <div style={s.card}>
        <p style={s.brand}>本人パス（Honin Pass）</p>
        <h1 style={s.h1}>本人確認の、その先へ。</h1>
        <p style={s.lead}>
          公的に本人確認された本人情報を、本人の同意のもと、必要な企業へ・必要な分だけ連携する
          サービスの MVP です。実際の JPKI へは接続せず、JPKI / PF 事業者から検証済み情報が
          返ってくる想定で、同意・属性の最小化・企業会員 DB 連携・監査ログまでを実装しています。
        </p>

        <div style={s.section}>
          <h2 style={s.h2}>デモを試す</h2>
          <p style={s.note}>
            架空のカラオケ店「カラオケ ミライ」の会員登録を、QR
            から入ったように体験できます（会員登録 → 本人確認 → マイページ）。
          </p>
          <Link href="/demo/karaoke" style={{ ...s.primary, display: "block", textAlign: "center", textDecoration: "none" }}>
            カラオケ会員登録デモ →
          </Link>

          <p style={{ ...s.note, marginTop: 20 }}>
            本人パス単体のフローだけ見たい場合：
          </p>
          <button
            style={s.secondary}
            disabled={busy !== null}
            onClick={() => startDemo("member")}
          >
            {busy === "member" ? "準備中…" : "会員登録フロー（氏名・生年月日・住所）"}
          </button>
          <button
            style={s.secondary}
            disabled={busy !== null}
            onClick={() => startDemo("age")}
          >
            {busy === "age" ? "準備中…" : "年齢確認フロー（20歳以上かどうかだけ）"}
          </button>
          {error && <p style={s.error}>{error}</p>}
        </div>

        <div style={s.section}>
          <h2 style={s.h2}>店舗・企業向け</h2>
          <p style={s.note}>
            登録セッション・会員・監査ログを確認できます（管理キーが必要）。
          </p>
          <Link href="/admin" style={s.link}>
            管理画面へ →
          </Link>
        </div>

        <p style={s.foot}>
          ソースコード / 設計は{" "}
          <a
            href="https://github.com/Naohide-Sugita"
            style={s.link}
            target="_blank"
            rel="noreferrer"
          >
            GitHub
          </a>
          （公開後）。
        </p>
      </div>
    </main>
  );
}

const s: Record<string, React.CSSProperties> = {
  main: {
    minHeight: "100dvh",
    display: "flex",
    justifyContent: "center",
    alignItems: "flex-start",
    padding: "40px 16px",
    background: "#f4f5f7",
  },
  card: {
    width: "100%",
    maxWidth: 560,
    background: "#fff",
    borderRadius: 12,
    padding: 32,
    boxShadow: "0 1px 4px rgba(0,0,0,0.12)",
    lineHeight: 1.8,
    color: "#1f2937",
  },
  brand: { margin: 0, fontSize: 13, color: "#6b7280", letterSpacing: "0.08em" },
  h1: { fontSize: 22, margin: "6px 0 14px" },
  lead: { fontSize: 14, color: "#374151", margin: "0 0 8px" },
  section: {
    marginTop: 28,
    paddingTop: 20,
    borderTop: "1px solid #eef0f3",
  },
  h2: { fontSize: 15, margin: "0 0 6px" },
  note: { fontSize: 13, color: "#6b7280", margin: "0 0 12px" },
  primary: {
    width: "100%",
    padding: "12px 16px",
    fontSize: 15,
    fontWeight: 600,
    color: "#fff",
    background: "#2563eb",
    border: "none",
    borderRadius: 8,
    cursor: "pointer",
  },
  secondary: {
    width: "100%",
    padding: "12px 16px",
    marginTop: 10,
    fontSize: 15,
    color: "#374151",
    background: "#fff",
    border: "1px solid #d1d5db",
    borderRadius: 8,
    cursor: "pointer",
  },
  link: { color: "#2563eb", textDecoration: "none", fontSize: 14 },
  error: { color: "#b91c1c", fontSize: 13, marginTop: 10 },
  foot: { fontSize: 12, color: "#9ca3af", marginTop: 28 },
};
