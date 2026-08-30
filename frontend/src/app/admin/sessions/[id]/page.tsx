"use client";

import { useParams } from "next/navigation";
import { ATTRIBUTE_LABELS } from "@/lib/api";
import { fmt } from "@/lib/admin";
import { useAdminData } from "../../useAdmin";
import { Guard } from "../../Guard";
import s from "../../admin.module.css";

type AuditLog = {
  event_type: string;
  actor_type: string;
  occurred_at: string;
  provider: string | null;
  required_condition: string | null;
  result: string | null;
  provided_attributes: { attributes?: string[] } | null;
  metadata: Record<string, unknown> | null;
};

type Detail = {
  session_id: string;
  created_at: string;
  merchant_name: string;
  store_name: string;
  purpose: string;
  status: string;
  required_attributes: string[];
  expires_at: string;
  completed_at: string | null;
  consent: {
    accepted: boolean;
    consented_at: string;
    purpose_snapshot: string;
    recipient_snapshot: string;
    attributes: string[];
  } | null;
  verification: {
    provider: string;
    status: string;
    subject_id: string | null;
    verified_at: string | null;
    failure_reason_code: string | null;
    verified_attribute_codes: string[];
  } | null;
  provided_to_company: string[];
  member: {
    member_id: string;
    name: string | null;
    birth_date: string | null;
    address: string | null;
    identity_verified: boolean;
    identity_verified_at: string | null;
  } | null;
  audit_logs: AuditLog[];
};

const labels = (codes: string[]) =>
  codes.map((c) => ATTRIBUTE_LABELS[c] ?? c).join("・") || "-";

export default function AdminSessionDetail() {
  const { id } = useParams<{ id: string }>();
  const state = useAdminData<Detail>(`/registration-sessions/${id}`);

  return (
    <>
      <h1 className={s.h1}>セッション詳細</h1>
      <Guard state={state}>
        {state.status === "ok" && <Body d={state.data} />}
      </Guard>
    </>
  );
}

function Body({ d }: { d: Detail }) {
  return (
    <>
      <div className={s.section}>
        <h2>セッション</h2>
        <dl className={s.kv}>
          <dt>session_id</dt>
          <dd>{d.session_id}</dd>
          <dt>提供先</dt>
          <dd>
            {d.merchant_name} / {d.store_name}
          </dd>
          <dt>利用目的</dt>
          <dd>{d.purpose}</dd>
          <dt>要求属性</dt>
          <dd>{labels(d.required_attributes)}</dd>
          <dt>ステータス</dt>
          <dd>
            <span className={s.badge}>{d.status}</span>
          </dd>
          <dt>作成 / 期限 / 完了</dt>
          <dd>
            {fmt(d.created_at)} / {fmt(d.expires_at)} /{" "}
            {d.completed_at ? fmt(d.completed_at) : "-"}
          </dd>
        </dl>
      </div>

      <div className={s.section}>
        <h2>同意</h2>
        {d.consent ? (
          <dl className={s.kv}>
            <dt>同意</dt>
            <dd>{d.consent.accepted ? "同意" : "不同意"}</dd>
            <dt>日時</dt>
            <dd>{fmt(d.consent.consented_at)}</dd>
            <dt>目的（控え）</dt>
            <dd>{d.consent.purpose_snapshot}</dd>
            <dt>提供先（控え）</dt>
            <dd>{d.consent.recipient_snapshot}</dd>
            <dt>同意した属性</dt>
            <dd>{labels(d.consent.attributes)}</dd>
          </dl>
        ) : (
          <p className={s.muted}>なし</p>
        )}
      </div>

      <div className={s.section}>
        <h2>本人確認（PF）</h2>
        {d.verification ? (
          <dl className={s.kv}>
            <dt>provider / 状態</dt>
            <dd>
              {d.verification.provider} / {d.verification.status}
            </dd>
            <dt>subject_id</dt>
            <dd>{d.verification.subject_id ?? "-"}</dd>
            <dt>確認日時</dt>
            <dd>{fmt(d.verification.verified_at)}</dd>
            <dt>失敗理由</dt>
            <dd>{d.verification.failure_reason_code ?? "-"}</dd>
            <dt>PF が返した属性</dt>
            <dd>{labels(d.verification.verified_attribute_codes)}</dd>
          </dl>
        ) : (
          <p className={s.muted}>なし</p>
        )}
      </div>

      <div className={s.section}>
        <h2>企業へ提供した属性</h2>
        <p>{labels(d.provided_to_company)}</p>
      </div>

      <div className={s.section}>
        <h2>会員登録結果</h2>
        {d.member ? (
          <dl className={s.kv}>
            <dt>member_id</dt>
            <dd>{d.member.member_id}</dd>
            <dt>氏名</dt>
            <dd>{d.member.name ?? "-"}</dd>
            <dt>生年月日</dt>
            <dd>{d.member.birth_date ?? "-"}</dd>
            <dt>住所</dt>
            <dd>{d.member.address ?? "-"}</dd>
            <dt>本人確認済み</dt>
            <dd>
              {d.member.identity_verified ? "はい" : "いいえ"}（
              {fmt(d.member.identity_verified_at)}）
            </dd>
          </dl>
        ) : (
          <p className={s.muted}>会員は作成されていません（年齢確認モード等）</p>
        )}
      </div>

      <div className={s.section}>
        <h2>監査ログ</h2>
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
            {d.audit_logs.map((log, i) => (
              <tr key={i}>
                <td>{fmt(log.occurred_at)}</td>
                <td>{log.event_type}</td>
                <td>{log.actor_type}</td>
                <td>{log.provider ?? "-"}</td>
                <td>{log.required_condition ?? "-"}</td>
                <td>{log.result ?? "-"}</td>
                <td>
                  {log.provided_attributes?.attributes
                    ? labels(log.provided_attributes.attributes)
                    : "-"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
