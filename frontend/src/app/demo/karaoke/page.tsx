"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { API_BASE } from "@/lib/api";

const KARAOKE_STORE_CODE = "karaoke-mirai-001";

export default function KaraokeSignup() {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const start = async () => {
    setBusy(true);
    setError("");
    try {
      const seed = await fetch(`${API_BASE}/api/v1/mock/seed`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      if (!seed.ok) throw new Error(`seed ${seed.status}`);
      const { stores } = await seed.json();
      const store = stores.find(
        (s: { store_code: string }) => s.store_code === KARAOKE_STORE_CODE,
      );
      if (!store) throw new Error("karaoke store not seeded");

      const ses = await fetch(`${API_BASE}/api/v1/registration-sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          store_id: store.store_id,
          purpose: "カラオケ ミライ 会員登録および本人確認",
          required_attributes: ["name", "birth_date", "address"],
        }),
      });
      if (!ses.ok) throw new Error(`session ${ses.status}`);
      const { public_token } = await ses.json();
      router.push(`/r/${public_token}?next=/demo/karaoke/mypage`);
    } catch (e) {
      setError(`開始に失敗しました（${String(e)}）`);
      setBusy(false);
    }
  };

  return (
    <main style={s.main}>
      <div style={s.card}>
        <div style={s.header}>
          <span style={s.logo}>♪ カラオケ ミライ</span>
        </div>
        <div style={s.body}>
          <h1 style={s.h1}>会員登録</h1>
          <p style={s.lead}>
            カラオケ ミライの会員登録には、公的 ID による本人確認が必要です。
            氏名・生年月日・住所を、本人の同意のもとで登録します。
          </p>
          <ul style={s.list}>
            <li>入会金・年会費：無料（デモ）</li>
            <li>ルーム料金 20% OFF ／ ドリンクバー付</li>
            <li>本人確認済み会員として登録されます</li>
          </ul>

          <button style={s.primary} disabled={busy} onClick={start}>
            {busy ? "準備中…" : "本人確認を実施して会員登録"}
          </button>
          {error && <p style={s.error}>{error}</p>}
          <p style={s.note}>
            ※ これは本人パスのデモです。カラオケ ミライは架空の企業で、登録される
            氏名などもデモ用の固定値です。
          </p>
        </div>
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
    padding: "24px 16px",
    background: "#fff7ed",
  },
  card: {
    width: "100%",
    maxWidth: 460,
    background: "#fff",
    borderRadius: 14,
    overflow: "hidden",
    boxShadow: "0 2px 10px rgba(234,88,12,0.18)",
  },
  header: {
    background: "linear-gradient(135deg,#f97316,#ea580c)",
    color: "#fff",
    padding: "18px 24px",
  },
  logo: { fontSize: 18, fontWeight: 700, letterSpacing: "0.04em" },
  body: { padding: 24, lineHeight: 1.8, color: "#1f2937" },
  h1: { fontSize: 20, margin: "0 0 12px" },
  lead: { fontSize: 14, color: "#374151", margin: "0 0 14px" },
  list: {
    margin: "0 0 22px",
    paddingLeft: 18,
    fontSize: 14,
    color: "#374151",
  },
  primary: {
    width: "100%",
    padding: "14px 16px",
    fontSize: 16,
    fontWeight: 700,
    color: "#fff",
    background: "#ea580c",
    border: "none",
    borderRadius: 10,
    cursor: "pointer",
  },
  note: { fontSize: 12, color: "#9ca3af", marginTop: 16 },
  error: { color: "#b91c1c", fontSize: 13, marginTop: 10 },
};
