"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  API_BASE,
  ATTRIBUTE_LABELS,
  type PublicSession,
} from "@/lib/api";

type Phase =
  | "loading"
  | "ready"
  | "submitting"
  | "consented"
  | "cancelled"
  | "error";

const ERROR_BY_STATUS: Record<number, string> = {
  404: "このQRのセッションが見つかりません。",
  409: "このQRは使用済みか、無効な状態です。",
  410: "このQRは期限切れです。店舗で新しいQRを発行してください。",
};

export default function ConsentPage() {
  const params = useParams<{ token: string }>();
  const token = params.token;

  const [phase, setPhase] = useState<Phase>("loading");
  const [session, setSession] = useState<PublicSession | null>(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(
          `${API_BASE}/api/v1/public/registration-sessions/${token}`,
        );
        if (!active) return;
        if (!res.ok) {
          setMessage(ERROR_BY_STATUS[res.status] ?? "読み込みに失敗しました。");
          setPhase("error");
          return;
        }
        const data: PublicSession = await res.json();
        setSession(data);
        if (data.status === "CONSENTED") setPhase("consented");
        else if (data.status === "CANCELLED") setPhase("cancelled");
        else setPhase("ready");
      } catch {
        if (active) {
          setMessage("APIに接続できません。");
          setPhase("error");
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [token]);

  const submit = useCallback(
    async (accepted: boolean) => {
      if (!session) return;
      setPhase("submitting");
      try {
        const res = await fetch(
          `${API_BASE}/api/v1/public/registration-sessions/${token}/consents`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              accepted,
              attributes: accepted ? session.required_attributes : [],
            }),
          },
        );
        if (!res.ok) {
          setMessage(
            ERROR_BY_STATUS[res.status] ?? "送信に失敗しました。",
          );
          setPhase("error");
          return;
        }
        setPhase(accepted ? "consented" : "cancelled");
      } catch {
        setMessage("APIに接続できません。");
        setPhase("error");
      }
    },
    [session, token],
  );

  return (
    <main style={styles.main}>
      <div style={styles.card}>
        <p style={styles.brand}>本人パス</p>

        {phase === "loading" && <p>読み込み中…</p>}

        {phase === "error" && <p style={styles.error}>{message}</p>}

        {phase === "cancelled" && (
          <p>情報提供はキャンセルされました。このまま画面を閉じてください。</p>
        )}

        {phase === "consented" && (
          <>
            <h1 style={styles.h1}>同意が完了しました</h1>
            <p>
              続いて公的IDによる本人確認へ進みます。
              <br />
              （本人確認画面は未実装：この先の工程で作成します）
            </p>
          </>
        )}

        {(phase === "ready" || phase === "submitting") && session && (
          <>
            <h1 style={styles.h1}>
              {session.merchant_name} へ、以下の情報を提供します
            </h1>
            <dl style={styles.dl}>
              <dt style={styles.dt}>店舗</dt>
              <dd style={styles.dd}>{session.store_name}</dd>
              <dt style={styles.dt}>利用目的</dt>
              <dd style={styles.dd}>{session.purpose}</dd>
              <dt style={styles.dt}>提供する情報</dt>
              <dd style={styles.dd}>
                <ul style={styles.ul}>
                  {session.required_attributes.map((code) => (
                    <li key={code}>
                      ✓ {ATTRIBUTE_LABELS[code] ?? code}
                    </li>
                  ))}
                </ul>
              </dd>
            </dl>

            <button
              style={styles.primary}
              disabled={phase === "submitting"}
              onClick={() => submit(true)}
            >
              同意して本人確認へ進む
            </button>
            <button
              style={styles.secondary}
              disabled={phase === "submitting"}
              onClick={() => submit(false)}
            >
              キャンセル
            </button>
          </>
        )}
      </div>
    </main>
  );
}

const styles: Record<string, React.CSSProperties> = {
  main: {
    minHeight: "100dvh",
    display: "flex",
    justifyContent: "center",
    alignItems: "flex-start",
    padding: "24px 16px",
    background: "#f4f5f7",
  },
  card: {
    width: "100%",
    maxWidth: 420,
    background: "#fff",
    borderRadius: 12,
    padding: 24,
    boxShadow: "0 1px 4px rgba(0,0,0,0.12)",
    lineHeight: 1.7,
  },
  brand: { margin: 0, fontSize: 13, color: "#6b7280", letterSpacing: "0.08em" },
  h1: { fontSize: 18, margin: "8px 0 16px" },
  dl: { margin: "0 0 24px" },
  dt: { fontSize: 12, color: "#6b7280", marginTop: 12 },
  dd: { margin: "2px 0 0", fontSize: 15 },
  ul: { margin: 0, paddingLeft: 18 },
  error: { color: "#b91c1c" },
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
};
