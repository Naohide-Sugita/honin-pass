"use client";

import { fmt } from "@/lib/admin";
import { useAdminData } from "../useAdmin";
import { Guard } from "../Guard";
import s from "../admin.module.css";

type AuditLog = {
  event_type: string;
  actor_type: string;
  occurred_at: string;
  provider: string | null;
  required_condition: string | null;
  result: string | null;
  provided_attributes: { attributes?: string[] } | null;
};

export default function AdminAuditLogs() {
  const state = useAdminData<AuditLog[]>("/audit-logs");

  return (
    <>
      <h1 className={s.h1}>監査ログ</h1>
      <p className={s.muted}>新しい順・最大 100 件。</p>
      <Guard state={state}>
        {state.status === "ok" && (
          <table className={s.table}>
            <thead>
              <tr>
                <th>日時</th>
                <th>イベント</th>
                <th>actor</th>
                <th>provider</th>
                <th>条件</th>
                <th>結果</th>
                <th>属性</th>
              </tr>
            </thead>
            <tbody>
              {state.data.map((log, i) => (
                <tr key={i}>
                  <td>{fmt(log.occurred_at)}</td>
                  <td>{log.event_type}</td>
                  <td>{log.actor_type}</td>
                  <td>{log.provider ?? "-"}</td>
                  <td>{log.required_condition ?? "-"}</td>
                  <td>{log.result ?? "-"}</td>
                  <td>
                    {log.provided_attributes?.attributes?.join("・") || "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Guard>
    </>
  );
}
