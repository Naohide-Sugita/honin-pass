"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  API_BASE,
  ATTRIBUTE_LABELS,
  DEMO_VERIFIED_ATTRIBUTES,
  type PublicSession,
} from "@/lib/api";

type Step =
  | "loading"
  | "consent"
  | "verify"
  | "verified"
  | "verify_failed"
  | "cancelled"
  | "error";

const ERROR_BY_STATUS: Record<number, string> = {
  404: "このQRのセッションが見つかりません。",
  409: "このQRは使用済みか、無効な状態です。",
  410: "このQRは期限切れです。店舗で新しいQRを発行してください。",
};

const base = (token: string) =>
  `${API_BASE}/api/v1/public/registration-sessions/${token}`;

export default function RegistrationFlowPage() {
  const { token } = useParams<{ token: string }>();

  const [step, setStep] = useState<Step>("loading");
  const [session, setSession] = useState<PublicSession | null>(null);
  const [verificationId, setVerificationId] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const fail = useCallback((res?: Response) => {
    setMessage(
      (res && ERROR_BY_STATUS[res.status]) ?? "APIに接続できません。",
    );
    setStep("error");
  }, []);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const res = await fetch(base(token));
        if (!active) return;
        if (!res.ok) return fail(res);
        const data: PublicSession = await res.json();
        setSession(data);
        if (data.status === "CANCELLED") setStep("cancelled");
        else if (data.status === "VERIFYING") setStep("verify");
        else if (data.status === "VERIFIED") setStep("verified");
        else if (data.status === "CONSENTED") setStep("verify");
        else setStep("consent");
      } catch {
        if (active) fail();
      }
    })();
    return () => {
      active = false;
    };
  }, [token, fail]);

  const startVerification = useCallback(async () => {
    const res = await fetch(`${base(token)}/verifications`, { method: "POST" });
    if (!res.ok) {
      fail(res);
      return null;
    }
    const data = await res.json();
    setVerificationId(data.verification_id);
    return data.verification_id as string;
  }, [token, fail]);

  const onConsent = useCallback(
    async (accepted: boolean) => {
      if (!session) return;
      setBusy(true);
      try {
        const res = await fetch(`${base(token)}/consents`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            accepted,
            attributes: accepted ? session.required_attributes : [],
          }),
        });
        if (!res.ok) return fail(res);
        if (!accepted) {
          setStep("cancelled");
          return;
        }
        const vid = await startVerification();
        if (vid) setStep("verify");
      } catch {
        fail();
      } finally {
        setBusy(false);
      }
    },
    [session, token, fail, startVerification],
  );

  const completeVerification = useCallback(
    async (success: boolean) => {
      setBusy(true);
      try {
        let vid = verificationId;
        if (!vid) vid = await startVerification();
        if (!vid) return;
        const res = await fetch(
          `${API_BASE}/api/v1/mock/pf/verifications/${vid}/complete`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(
              success
                ? {
                    result: "SUCCESS",
                    subject_id: "mock_subject_001",
                    verified_attributes: DEMO_VERIFIED_ATTRIBUTES,
                  }
                : { result: "FAILED", reason_code: "USER_CANCELLED" },
            ),
          },
        );
        if (!res.ok) return fail(res);
        setStep(success ? "verified" : "verify_failed");
      } catch {
        fail();
      } finally {
        setBusy(false);
      }
    },
    [verificationId, startVerification, fail],
  );

  return (
    <main style={styles.main}>
      <div style={styles.card}>
        <p style={styles.brand}>本人パス</p>

        {step === "loading" && <p>読み込み中…</p>}
        {step === "error" && <p style={styles.error}>{message}</p>}
        {step === "cancelled" && (
          <p>情報提供はキャンセルされました。画面を閉じてください。</p>
        )}

        {step === "consent" && session && (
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
                    <li key={code}>✓ {ATTRIBUTE_LABELS[code] ?? code}</li>
                  ))}
                </ul>
              </dd>
            </dl>
            <button style={styles.primary} disabled={busy} onClick={() => onConsent(true)}>
              同意して本人確認へ進む
            </button>
            <button style={styles.secondary} disabled={busy} onClick={() => onConsent(false)}>
              キャンセル
            </button>
          </>
        )}

        {step === "verify" && (
          <>
            <h1 style={styles.h1}>公的IDによる本人確認（デモ）</h1>
            <p>
              この画面では、JPKI / PF事業者から本人確認済みの情報が返却される処理を
              疑似的に再現します。
            </p>
            <button style={styles.primary} disabled={busy} onClick={() => completeVerification(true)}>
              本人確認を成功させる
            </button>
            <button style={styles.secondary} disabled={busy} onClick={() => completeVerification(false)}>
              本人確認を失敗させる
            </button>
          </>
        )}

        {step === "verified" && (
          <>
            <h1 style={styles.h1}>本人確認が完了しました</h1>
            <p>
              検証済みの情報が {session?.merchant_name ?? "企業"} へ連携されます。
              <br />
              （会員登録・完了画面はこの先の工程で作成します）
            </p>
          </>
        )}

        {step === "verify_failed" && (
          <>
            <h1 style={styles.h1}>本人確認に失敗しました</h1>
            <p>会員登録は行われません。店舗にお問い合わせください。</p>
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
