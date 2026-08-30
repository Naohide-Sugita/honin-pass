"use client";

import Link from "next/link";
import { fmt, shortId } from "@/lib/admin";
import { useAdminData } from "../useAdmin";
import { Guard } from "../Guard";
import s from "../admin.module.css";

type Member = {
  member_id: string;
  merchant_name: string;
  source_session_id: string;
  name: string | null;
  birth_date: string | null;
  address: string | null;
  identity_verified: boolean;
  identity_verified_at: string | null;
  created_at: string;
};

export default function AdminMembers() {
  const state = useAdminData<Member[]>("/members");

  return (
    <>
      <h1 className={s.h1}>会員</h1>
      <Guard state={state}>
        {state.status === "ok" && (
          <table className={s.table}>
            <thead>
              <tr>
                <th>作成日時</th>
                <th>member</th>
                <th>企業</th>
                <th>氏名</th>
                <th>生年月日</th>
                <th>住所</th>
                <th>本人確認</th>
                <th>由来セッション</th>
              </tr>
            </thead>
            <tbody>
              {state.data.map((m) => (
                <tr key={m.member_id}>
                  <td>{fmt(m.created_at)}</td>
                  <td>{shortId(m.member_id)}</td>
                  <td>{m.merchant_name}</td>
                  <td>{m.name ?? "-"}</td>
                  <td>{m.birth_date ?? "-"}</td>
                  <td>{m.address ?? "-"}</td>
                  <td>{m.identity_verified ? "済" : "-"}</td>
                  <td>
                    <Link href={`/admin/sessions/${m.source_session_id}`}>
                      {shortId(m.source_session_id)}
                    </Link>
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
