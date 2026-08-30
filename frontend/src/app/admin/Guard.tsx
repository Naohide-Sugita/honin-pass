"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import s from "./admin.module.css";

type Loadable =
  | { status: "loading" }
  | { status: "unauthorized" }
  | { status: "error"; message: string }
  | { status: "ok"; data: unknown };

export function Guard({
  state,
  children,
}: {
  state: Loadable;
  children: ReactNode;
}) {
  if (state.status === "loading") return <p className={s.muted}>読み込み中…</p>;
  if (state.status === "unauthorized")
    return (
      <p className={s.muted}>
        管理キーが未設定か無効です。<Link href="/admin">管理トップ</Link>で設定してください。
      </p>
    );
  if (state.status === "error")
    return <p className={s.muted}>読み込みエラー: {state.message}</p>;
  return <>{children}</>;
}
