import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  workers: 1,
  timeout: 60_000,
  use: {
    baseURL: process.env.E2E_URL || 'http://127.0.0.1:8002',
    viewport: { width: 1440, height: 900 },
    headless: true,
    launchOptions: { executablePath: process.env.E2E_BROWSER_PATH || undefined },
  },
})
