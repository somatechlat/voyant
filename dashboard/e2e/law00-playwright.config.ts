// VOY-ARCH-LAW-00 (PLAN-GOV-09) — lane-isolated Playwright config for the
// NO-FALLBACK law's frontend evidence (P0-C).
//
// Mirrors `scraper-playwright.config.ts` (PLAN-M4-01): the shared
// `playwright.config.ts` runs the dev server on port 3000 with
// `reuseExistingServer: true`, and a peer agent's run tearing that server down
// kills a sibling lane mid-run (captured 2026-12-16). This config pins the law
// evidence to the lane server on port 3210 (strict) and only runs the
// `law00-*.spec.ts` family — the shared config stays untouched.
//
// Usage: `npx playwright test -c e2e/law00-playwright.config.ts`

import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
    // This file lives IN `e2e/`; `testDir: '.'` = the e2e directory itself.
    testDir: '.',
    testMatch: 'law00-*.spec.ts',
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
