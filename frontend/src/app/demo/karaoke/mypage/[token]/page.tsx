"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { API_BASE } from "@/lib/api";

type Member = {
  member_id: string;
  merchant_name: string;
  name: string | null;
  birth_date: string | null;
  address: string | null;
  identity_verified: boolean;
  registered_at: string;
};

export default function KaraokeMyPage() {
  const { token } = useParams<{ token: string }>();
  const [member, setMember] = useState<Member | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "notfound">(
    "loading",
  );

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/api/v1/public/registration-sessions/${token}/member`)
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then((m: Member) => active && (setMember(m), setState("ready")))
      .catch(() => active && setState("notfound"));
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <main style={s.main}>
      <div style={s.card}>
        <div style={s.header}>
          <span style={s.logo}>♪ カラオケ ミライ</span>
          <span style={s.headerSub}>マイページ</span>
        </div>
        <div style={s.body}>
          {state === "loading" && <p>読み込み中…</p>}
          {state === "notfound" && (
            <>
              <p>会員情報が見つかりません。</p>
              <Link href="/demo/karaoke" style={s.link}>
                会員登録へ戻る
              </Link>
            </>
          )}
          {state === "ready" && member && (
            <>
              <div style={s.badge}>会員登録が完了しました</div>
              <p style={s.hello}>
                {member.name} さん、ようこそ。
              </p>
              <dl style={s.dl}>
                <dt style={s.dt}>会員番号</dt>
                <dd style={s.dd}>
                  KM-{member.member_id.slice(0, 8).toUpperCase()}
                </dd>
                <dt style={s.dt}>氏名</dt>
                <dd style={s.dd}>{member.name ?? "-"}</dd>
                <dt style={s.dt}>生年月日</dt>
                <dd style={s.dd}>{member.birth_date ?? "-"}</dd>
                <dt style={s.dt}>住所</dt>
                <dd style={s.dd}>{member.address ?? "-"}</dd>
                <dt style={s.dt}>本人確認</dt>
                <dd style={s.dd}>
                  {member.identity_verified ? "✓ 確認済み" : "未"}
                </dd>
                <dt style={s.dt}>登録日時</dt>
                <dd style={s.dd}>
                  {new Date(member.registered_at).toLocaleString("ja-JP")}
                </dd>
              </dl>
              <p style={s.note}>
                これらの情報は、本人パス経由で {member.merchant_name}{" "}
                の会員データベースに登録されました（本人が同意した項目のみ）。
              </p>
            </>
          )}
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
    display: "flex",
    alignItems: "baseline",
    justifyContent: "space-between",
  },
  logo: { fontSize: 18, fontWeight: 700, letterSpacing: "0.04em" },
  headerSub: { fontSize: 12, opacity: 0.9 },
  body: { padding: 24, lineHeight: 1.8, color: "#1f2937" },
  badge: {
    display: "inline-block",
    background: "#dcfce7",
    color: "#166534",
    fontWeight: 700,
    fontSize: 13,
    padding: "4px 12px",
    borderRadius: 999,
  },
  hello: { fontSize: 16, margin: "12px 0 16px" },
  dl: {
    display: "grid",
    gridTemplateColumns: "88px 1fr",
    gap: "6px 12px",
    margin: "0 0 18px",
  },
  dt: { color: "#6b7280", fontSize: 13 },
  dd: { margin: 0, fontSize: 14 },
  note: { fontSize: 12, color: "#9ca3af" },
  link: { color: "#ea580c", textDecoration: "none" },
};
