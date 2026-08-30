"use client";

import Link from "next/link";
import { fmt, shortId } from "@/lib/admin";
import { useAdminData } from "../useAdmin";
import { Guard } from "../Guard";
import s from "../admin.module.css";

type Row = {
  session_id: string;
  created_at: string;
  merchant_name: string;
  store_name: string;
  status: string;
  verification_status: string | null;
  verification_method: string | null;
  member_id: string | null;
};

export default function AdminSessions() {
  const state = useAdminData<Row[]>("/registration-sessions");

  return (
    <>
      <h1 className={s.h1}>登録セッション</h1>
      <Guard state={state}>
        {state.status === "ok" && (
          <table className={s.table}>
            <thead>
              <tr>
                <th>登録日時</th>
                <th>session</th>
                <th>店舗</th>
                <th>ステータス</th>
                <th>本人確認</th>
                <th>会員</th>
                <th>確認方式</th>
              </tr>
            </thead>
            <tbody>
              {state.data.map((r) => (
                <tr key={r.session_id}>
                  <td>{fmt(r.created_at)}</td>
                  <td>
                    <Link href={`/admin/sessions/${r.session_id}`}>
                      {shortId(r.session_id)}
                    </Link>
                  </td>
                  <td>
                    {r.merchant_name} / {r.store_name}
                  </td>
                  <td>
                    <span className={s.badge}>{r.status}</span>
                  </td>
                  <td>{r.verification_status ?? "-"}</td>
                  <td>{r.member_id ? shortId(r.member_id) : "-"}</td>
                  <td>{r.verification_method ?? "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Guard>
    </>
  );
}
