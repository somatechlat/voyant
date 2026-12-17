// PLAN-M4-01 — lane-isolated Playwright config for the 06 Web Data Console.
//
// Why this exists (observed, not theoretical): the shared `playwright.config.ts`
// runs the dev server on port 3000 with `reuseExistingServer: true`. When a
// peer agent's Playwright run finishes it tears down the server it started —
// and the 06 family suite running against the same port dies mid-run with
// `net::ERR_CONNECTION_REFUSED` (captured 2026-12-16). This config gives the
// 06 family its OWN dev server (port 3210, strict) so its evidence is stable
// and the shared config stays untouched for the other lanes.
//
// Usage: `npx playwright test -c e2e/scraper-playwright.config.ts`

import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
    // This file lives IN `e2e/`; `testDir: '.'` = the e2e directory itself.
    testDir: '.',
    testMatch: 'scraper-*.spec.ts',
    timeout: 60_000,
    retries: 0,
    reporter: 'list',
    use: {
        baseURL: 'http://localhost:3210',
        trace: 'retain-on-failure',
    },
    projects: [
        { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    ],
    webServer: {
        command: 'bunx vite --port 3210 --strictPort',
        // Config lives in `e2e/`; the app root is one level up (vite.config.ts).
        cwd: '..',
        url: 'http://localhost:3210',
        reuseExistingServer: true,
        timeout: 60_000,
    },
});
