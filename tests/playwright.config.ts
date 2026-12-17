import { defineConfig, devices } from '@playwright/test';

const PORT = 8091;

// Geräte nach dem, was Kundinnen tatsächlich in der Hand haben: kleine und aktuelle iPhones (WebKit = Safari-Engine),
// ein aktuelles und ein günstiges Android (Chromium). Moto G4 = Referenzgerät für schwache Handys (CPU gedrosselt).
export default defineConfig({
  testDir: './e2e',
  outputDir: './test-results',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: 0,
  reporter: [['list'], ['html', { open: 'never', outputFolder: './playwright-report' }]],
  use: {
    baseURL: `http://127.0.0.1:${PORT}`,
    locale: 'de-DE',
    timezoneId: 'Europe/Berlin',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'iphone-se', use: { ...devices['iPhone SE (3rd gen)'] } },
    { name: 'iphone-small', use: { ...devices['iPhone SE'] } },
    { name: 'iphone-15', use: { ...devices['iPhone 15'] } },
    { name: 'pixel-7', use: { ...devices['Pixel 7'] } },
    { name: 'galaxy-a55', use: { ...devices['Galaxy A55'] } },
    { name: 'low-end-android', use: { ...devices['Moto G4'] } },
    { name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } },
  ],
  webServer: {
    command: `node serve.mjs`,
    env: { PORT: String(PORT) },
    url: `http://127.0.0.1:${PORT}/`,
    // nie einen fremden Server übernehmen: serve.mjs eines anderen Worktrees würde dessen Dateien ausliefern
    reuseExistingServer: false,
  },
});
