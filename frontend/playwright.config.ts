import { defineConfig } from '@playwright/test'

const live = process.env.PULSO_TEST_BASE_URL
const port = process.env.PULSO_TEST_PORT ?? '8091'
const baseURL = live ?? `http://127.0.0.1:${port}`

export default defineConfig({
  testDir: './tests',
  workers: 1,
  timeout: 45000,
  expect: { timeout: 18000 },
  reporter: 'line',
  use: { baseURL, browserName: 'chromium', channel: process.env.PULSO_BROWSER_CHANNEL },
  webServer: live ? undefined : {
    command: 'uv run --project .. --locked python ../backend/serve.py',
    url: `${baseURL}/api/health`,
    env: {
      PULSO_DSN: process.env.PULSO_TEST_DSN ?? '',
      PULSO_DEMO: '1',
      UVICORN_PORT: port,
    },
    timeout: 30000,
  },
})
