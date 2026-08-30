import type { NextConfig } from "next";

// LAN の IP など localhost 以外から dev サーバへアクセスすると、Next が
// /_next/* の取得を 403 で弾く。許可するオリジンを環境変数で渡す（compose の LAN_HOST）。
const extraDevOrigins =
  process.env.ALLOWED_DEV_ORIGINS?.split(",")
    .map((s) => s.trim())
    .filter(Boolean) ?? [];

const nextConfig: NextConfig = {
  allowedDevOrigins: extraDevOrigins,
  // Cloud Run 向けの軽量な単体サーバ出力（.next/standalone）
  output: "standalone",
};

export default nextConfig;
