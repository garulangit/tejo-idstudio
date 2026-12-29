import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
export default defineConfig({
  testDir: "./e2e",
  timeout: 180000,
  workers: 1,
  expect: { timeout: 30000 },
  use: {
    launchOptions: {
      executablePath: existsSync("/usr/bin/chromium")
        ? "/usr/bin/chromium"
        : undefined,
    },
    locale: "id-ID",
    headless: true,
  },
});
