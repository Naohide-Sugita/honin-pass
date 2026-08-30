"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  API_BASE,
  ATTRIBUTE_LABELS,
  DEMO_BIRTH_DATE_ADULT,
  DEMO_BIRTH_DATE_MINOR,
  DEMO_VERIFIED_ATTRIBUTES,
  isAgeMode,
  type PublicSession,
} from "@/lib/api";

type Step =
  | "loading"
  | "consent"
  | "verify"
  | "done"
  | "cancelled"
  | "error"
  | "redirecting";

// 企業サイトから来た場合、完了後の戻り先（?next=/demo/karaoke/mypage 等）
const nextParam = (): string | null => {
  if (typeof window === "undefined") return null;
  const v = new URLSearchParams(window.location.search).get("next");
  return v && v.startsWith("/") ? v : null;
};

const ERROR_BY_STATUS: Record<number, string> = {
  404: "このQRのセッションが見つかりません。",
  409: "このQRは使用済みか、無効な状態です。",
  410: "このQRは期限切れです。店舗で新しいQRを発行してください。",
};

const base = (token: string) =>
  `${API_BASE}/api/v1/public/registration-sessions/${token}`;

const fmt = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("ja-JP") : "";

export default function RegistrationFlowPage() {
  const { token } = useParams<{ token: string }>();
  const router = useRouter();

  const [step, setStep] = useState<Step>("loading");
  const [session, setSession] = useState<PublicSession | null>(null);
  const [verificationId, setVerificationId] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const fail = useCallback((res?: Response) => {
    setMessage((res && ERROR_BY_STATUS[res.status]) ?? "APIに接続できません。");
    setStep("error");
  }, []);

  const load = useCallback(async (): Promise<PublicSession | null> => {
    const res = await fetch(base(token));
    if (!res.ok) {
      fail(res);
      return null;
    }
    const data: PublicSession = await res.json();
    setSession(data);
    return data;
  }, [token, fail]);

  const routeByStatus = useCallback(
    (data: PublicSession) => {
      if (data.status === "COMPLETED") {
        const next = nextParam();
        if (next && data.result?.mode === "member_registration") {
          setStep("redirecting");
          router.replace(`${next}/${token}`);
          return;
        }
        setStep("done");
        return;
      }
      if (["REGISTRATION_FAILED", "VERIFICATION_FAILED"].includes(data.status))
        setStep("done");
      else if (data.status === "CANCELLED") setStep("cancelled");
      else if (["CONSENTED", "VERIFYING"].includes(data.status))
        setStep("verify");
      else setStep("consent");
    },
    [router, token],
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await load();
        if (active && data) routeByStatus(data);
      } catch {
        if (active) fail();
      }
    })();
    return () => {
      active = false;
    };
  }, [load, routeByStatus, fail]);

  const startVerification = useCallback(async () => {
    const res = await fetch(`${base(token)}/verifications`, { method: "POST" });
    if (!res.ok) {
      fail(res);
      return null;
    }
    const vid = (await res.json()).verification_id as string;
    setVerificationId(vid);
    return vid;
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
        if (!accepted) return setStep("cancelled");
        if (await startVerification()) setStep("verify");
      } catch {
        fail();
      } finally {
        setBusy(false);
      }
    },
    [session, token, fail, startVerification],
  );

  const complete = useCallback(
    async (verifiedAttributes: Record<string, string> | null) => {
      setBusy(true);
      try {
        const vid = verificationId ?? (await startVerification());
        if (!vid) return;
        const res = await fetch(
          `${API_BASE}/api/v1/mock/pf/verifications/${vid}/complete`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(
              verifiedAttributes
                ? {
                    result: "SUCCESS",
                    subject_id: "mock_subject_001",
                    verified_attributes: verifiedAttributes,
                  }
                : { result: "FAILED", reason_code: "USER_CANCELLED" },
            ),
          },
        );
        if (!res.ok) return fail(res);
        const data = await load();
        if (data) routeByStatus(data);
      } catch {
        fail();
      } finally {
        setBusy(false);
      }
    },
    [verificationId, startVerification, fail, load, routeByStatus],
  );

  const ageMode = isAgeMode(session);

  return (
    <main style={styles.main}>
      <div style={styles.card}>
        <p style={styles.brand}>本人パス</p>

        {step === "loading" && <p>読み込み中…</p>}
        {step === "redirecting" && (
          <p>本人確認が完了しました。会員登録へ戻ります…</p>
        )}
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
              JPKI / PF事業者から本人確認済みの情報が返却される処理を疑似的に再現します。
            </p>
            {ageMode ? (
              <>
                <button
                  style={styles.primary}
                  disabled={busy}
                  onClick={() => complete({ birth_date: DEMO_BIRTH_DATE_ADULT })}
                >
                  20歳以上として実行
                </button>
                <button
                  style={styles.secondary}
                  disabled={busy}
                  onClick={() => complete({ birth_date: DEMO_BIRTH_DATE_MINOR })}
                >
                  20歳未満として実行
                </button>
              </>
            ) : (
              <>
                <button
                  style={styles.primary}
                  disabled={busy}
                  onClick={() => complete(DEMO_VERIFIED_ATTRIBUTES)}
                >
                  本人確認を成功させる
                </button>
                <button
                  style={styles.secondary}
                  disabled={busy}
                  onClick={() => complete(null)}
                >
                  本人確認を失敗させる
                </button>
              </>
            )}
          </>
        )}

        {step === "done" && session && <Done session={session} />}
      </div>
    </main>
  );
}

function Done({ session }: { session: PublicSession }) {
  const r = session.result;

  if (session.status === "VERIFICATION_FAILED") {
    return (
      <>
        <h1 style={styles.h1}>本人確認に失敗しました</h1>
        <p>会員登録は行われませんでした。店舗にお問い合わせください。</p>
      </>
    );
  }

  if (!r || r.failed || session.status === "REGISTRATION_FAILED") {
    return (
      <>
        <h1 style={styles.h1}>登録に失敗しました</h1>
        <p>会員登録は行われませんでした。店舗にお問い合わせください。</p>
      </>
    );
  }

  if (r.mode === "age_verification") {
    const pass = r.age_check_result === "PASS";
    return (
      <>
        <h1 style={styles.h1}>年齢確認が完了しました</h1>
        <dl style={styles.dl}>
          <dt style={styles.dt}>確認条件</dt>
          <dd style={styles.dd}>20歳以上</dd>
          <dt style={styles.dt}>結果</dt>
          <dd style={{ ...styles.dd, color: pass ? "#166534" : "#b91c1c" }}>
            {pass ? "適合" : "適合しません"}
          </dd>
          <dt style={styles.dt}>確認方法</dt>
          <dd style={styles.dd}>公的ID（{r.verification_method}）</dd>
          <dt style={styles.dt}>確認日時</dt>
          <dd style={styles.dd}>{fmt(r.verified_at)}</dd>
        </dl>
        <p style={styles.note}>生年月日は店舗へ提供されていません。</p>
      </>
    );
  }

  return (
    <>
      <h1 style={styles.h1}>本人確認と会員登録が完了しました</h1>
      <dl style={styles.dl}>
        <dt style={styles.dt}>提供先</dt>
        <dd style={styles.dd}>{session.merchant_name}</dd>
        <dt style={styles.dt}>提供した情報</dt>
        <dd style={styles.dd}>
          {r.provided_attributes.map((c) => ATTRIBUTE_LABELS[c] ?? c).join("・")}
        </dd>
        <dt style={styles.dt}>確認方法</dt>
        <dd style={styles.dd}>公的ID（{r.verification_method}）</dd>
        <dt style={styles.dt}>確認日時</dt>
        <dd style={styles.dd}>{fmt(r.verified_at)}</dd>
      </dl>
    </>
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
  dl: { margin: "0 0 20px" },
  dt: { fontSize: 12, color: "#6b7280", marginTop: 12 },
  dd: { margin: "2px 0 0", fontSize: 15 },
  ul: { margin: 0, paddingLeft: 18 },
  note: { fontSize: 13, color: "#6b7280" },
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
