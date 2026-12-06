import { defineConfig, devices } from '@playwright/test'

// e2e гоняются против РЕАЛЬНОГО backend в sandbox-режиме оплат.
// Перед запуском (см. docs/frontend/TESTING.md):
//   1) docker compose up -d  с PAYMENTS_MODE=provider PAYMENTS_PROVIDER=sandbox
//      PAYMENTS_PUBLIC_WEB_BASE_URL=http://localhost:3000 PAYMENTS_PUBLIC_API_BASE_URL=http://localhost:8000
//   2) pnpm api:seed:catalog
// web dev-сервер поднимается автоматически (webServer, переиспользует уже запущенный).
// Если dev уже крутится на другом порту — задать E2E_BASE_URL, иначе Playwright
// попытается поднять свой и упрётся в занятый лок .next/dev.
const baseURL = process.env.E2E_BASE_URL ?? 'http://localhost:3000'
const devPort = new URL(baseURL).port || '3000'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: 'list',
  // next dev компилирует роут при первом обращении (несколько секунд) — держим щедрые таймауты.
  // Для CI лучше гонять против production-сборки (next build && next start).
  timeout: 120_000,
  expect: { timeout: 30_000 },
  use: {
    baseURL,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: {
    command: `pnpm dev --port ${devPort}`,
    url: baseURL,
    reuseExistingServer: true,
    timeout: 120_000,
  },
})
