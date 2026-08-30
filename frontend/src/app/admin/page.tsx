"use client";

import { useEffect, useState } from "react";
import { getAdminKey, setAdminKey } from "@/lib/admin";
import s from "./admin.module.css";

export default function AdminHome() {
  const [key, setKey] = useState("");
  const [saved, setSaved] = useState(false);

  // localStorage はマウント後にしか読めない
  // eslint-disable-next-line react-hooks/set-state-in-effect
  useEffect(() => setKey(getAdminKey()), []);

  return (
    <>
      <h1 className={s.h1}>本人パス 管理</h1>
      <p className={s.muted}>
        公開デモ環境では管理キーなしで閲覧できます。上のメニュー（登録セッション /
        会員 / 監査ログ）からご覧ください。ローカル・本番ではキーが必要です。
      </p>
      <p className={s.muted}>
        キーはブラウザにのみ保存され、各リクエストの<code> X-Admin-Key </code>
        ヘッダで送られます。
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
    </>
  );
}
