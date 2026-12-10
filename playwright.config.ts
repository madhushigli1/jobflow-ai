import { defineConfig, devices } from "@playwright/test";

const WEB_PORT = Number(process.env.E2E_WEB_PORT ?? 13765);
const API_PORT = Number(process.env.E2E_API_PORT ?? 18765);
const DATABASE_URL =
  process.env.E2E_DATABASE_URL ?? "postgresql+asyncpg://jobflow:jobflow@localhost:5432/jobflow";
const REDIS_URL = process.env.E2E_REDIS_URL ?? "redis://localhost:6379/2";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      name: "api",
      cwd: "./backend",
      command: `uv run alembic upgrade head && uv run python -m app.seed && uv run uvicorn app.main:app --port ${API_PORT}`,
      url: `http://localhost:${API_PORT}/healthz`,
      env: {
        DATABASE_URL,
        REDIS_URL,
        ENVIRONMENT: "test",
        ANTHROPIC_API_KEY: "",
        DEMO_ACCOUNTS_PER_HOUR: "1000",
      },
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      name: "web",
      command: `npm run build && npm run start -- -p ${WEB_PORT}`,
      url: `http://localhost:${WEB_PORT}`,
      env: { BACKEND_URL: `http://localhost:${API_PORT}` },
      reuseExistingServer: !process.env.CI,
      timeout: 300_000,
    },
  ],
});
