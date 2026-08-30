import { defineConfig } from "@playwright/test";

// 結合テスト前提: `docker compose up` でフロント(3000)/API(8000)/postgres が起動していること。
export default defineConfig({
  testDir: "./tests",
  timeout: 30_000,
  fullyParallel: false, // 共有 DB のため直列
  workers: 1,
  reporter: [["list"], ["html", { outputFolder: "playwright-report", open: "never" }]],
  use: {
    baseURL: process.env.WEB_BASE_URL ?? "http://localhost:3000",
    trace: "retain-on-failure",
  },
});
