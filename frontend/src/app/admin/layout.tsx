import Link from "next/link";
import type { ReactNode } from "react";
import s from "./admin.module.css";

export default function AdminLayout({ children }: { children: ReactNode }) {
  return (
    <div className={s.wrap}>
      <nav className={s.nav}>
        <Link href="/admin">管理トップ</Link>
        <Link href="/admin/sessions">登録セッション</Link>
        <Link href="/admin/members">会員</Link>
        <Link href="/admin/audit-logs">監査ログ</Link>
      </nav>
      {children}
    </div>
  );
}
