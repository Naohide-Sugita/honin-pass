"use client";

import { useEffect, useState } from "react";
import { API_BASE } from "@/lib/api";
import { getAdminKey, setAdminKey } from "@/lib/admin";
import s from "./admin.module.css";

export default function AdminHome() {
  const [key, setKey] = useState("");
  const [saved, setSaved] = useState(false);
  const [resetMsg, setResetMsg] = useState("");
  const [resetting, setResetting] = useState(false);

  // localStorage はマウント後にしか読めない
  // eslint-disable-next-line react-hooks/set-state-in-effect
  useEffect(() => setKey(getAdminKey()), []);

  const reset = async () => {
    if (
      !confirm(
        "セッション・同意・本人確認・会員・監査ログをすべて削除します。よろしいですか？（店舗マスタは残ります）",
      )
    )
      return;
    setResetting(true);
    setResetMsg("");
    try {
      const res = await fetch(`${API_BASE}/api/v1/mock/reset`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Admin-Key": getAdminKey(),
        },
        body: "{}",
      });
      if (res.status === 401) {
        setResetMsg("管理キーが未設定か無効です。");
      } else if (!res.ok) {
        setResetMsg(`失敗しました（${res.status}）`);
      } else {
        setResetMsg("デモデータを削除しました。");
      }
    } catch {
      setResetMsg("APIに接続できません。");
    } finally {
      setResetting(false);
    }
  };

  return (
    <>
      <h1 className={s.h1}>本人パス 管理</h1>
      <p className={s.muted}>
        管理 API のキーを設定します。ブラウザにのみ保存され、各リクエストの
        <code> X-Admin-Key </code>ヘッダで送られます。
      </p>
      <div className={s.keyRow}>
        <input
          type="password"
          value={key}
          placeholder="ADMIN_API_KEY"
          onChange={(e) => {
            setKey(e.target.value);
            setSaved(false);
          }}
        />
        <button
          onClick={() => {
            setAdminKey(key);
            setSaved(true);
          }}
        >
          保存
        </button>
      </div>
      {saved && <p className={s.muted}>保存しました。</p>}
      <p className={s.muted}>
        上のメニューから 登録セッション / 会員 / 監査ログ を確認できます。
      </p>

      <div className={s.section}>
        <h2>デモデータのリセット</h2>
        <p className={s.muted}>
          まっさらな状態から試したいときに使います。フローで作られたデータ
          （セッション / 同意 / 本人確認 / 会員 / 監査ログ）を全削除します。店舗マスタは残ります。
        </p>
        <button onClick={reset} disabled={resetting}>
          {resetting ? "削除中…" : "デモデータをリセット"}
        </button>
        {resetMsg && <p className={s.muted}>{resetMsg}</p>}
      </div>
    </>
  );
}
