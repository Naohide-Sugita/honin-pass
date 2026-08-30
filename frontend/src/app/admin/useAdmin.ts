"use client";

/* 非同期 fetch の解決後に setState する標準パターン。active フラグでアンマウント後の更新を防ぐ。 */
/* eslint-disable react-hooks/set-state-in-effect */

import { useEffect, useState } from "react";
import { adminFetch, AdminUnauthorized } from "@/lib/admin";

type State<T> =
  | { status: "loading" }
  | { status: "unauthorized" }
  | { status: "error"; message: string }
  | { status: "ok"; data: T };

export function useAdminData<T>(path: string): State<T> {
  const [state, setState] = useState<State<T>>({ status: "loading" });

  useEffect(() => {
    let active = true;
    setState({ status: "loading" });
    adminFetch<T>(path)
      .then((data) => active && setState({ status: "ok", data }))
      .catch((e) => {
        if (!active) return;
        if (e instanceof AdminUnauthorized)
          setState({ status: "unauthorized" });
        else setState({ status: "error", message: String(e) });
      });
    return () => {
      active = false;
    };
  }, [path]);

  return state;
}
