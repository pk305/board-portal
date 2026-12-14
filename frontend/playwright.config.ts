import { defineConfig, devices } from "@playwright/test";

/**
 * End-to-end suites against a running, seeded portal (document 06, "Testing and
 * assurance"): e2e/a11y checks WCAG 2.2 level AA on core journeys with axe-core;
 * e2e/perf times core screens on an emulated 10 Mbps link.
 *
 * Accessibility suite (document 06, "Accessibility test": WCAG 2.2 level AA on
 * core journeys). Runs axe-core in Chromium against a running, seeded portal.
 *
 * The suite does not start servers itself: it needs the API with demo data
 * (`manage.py seed_demo`, MFA_REQUIRED=false) and the web app, e.g.
 *
 *   # API on 8100, its own database
 *   cd backend
 *   export DATABASE_URL=postgres://portal:...@localhost:5432/portal_e2e
 *   uv run python manage.py migrate --noinput && uv run python manage.py seed_demo
 *   CORS_ALLOWED_ORIGINS=http://127.0.0.1:3100 FRONTEND_URL=http://127.0.0.1:3100 MFA_REQUIRED=false \
 *     uv run python manage.py runserver 127.0.0.1:8100 --noreload
 *
 *   # Web on 3100 (production build)
 *   cd frontend && pnpm build
 *   PUBLIC_API_URL=http://127.0.0.1:8100 GRAPHQL_INTERNAL_URL=http://127.0.0.1:8100/graphql/ \
 *     PUBLIC_STORAGE_URL=http://127.0.0.1:9000 pnpm exec next start -p 3100 -H 127.0.0.1
 *
 *   # Then
 *   E2E_BASE_URL=http://127.0.0.1:3100 pnpm test:e2e   # or test:a11y / test:perf
 *
 * Environment: E2E_BASE_URL (default http://127.0.0.1:3100), E2E_PASSWORD
 * (default: the demo password; synthetic data only).
 */
// CI runs the suites as separate steps; E2E_SUITE keeps their reports apart.
const suite = process.env.E2E_SUITE ?? "all";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI
    ? [["list"], ["html", { open: "never", outputFolder: `playwright-report/${suite}` }]]
    : [["list"]],
  outputDir: `test-results/${suite}`,
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:3100",
    locale: "en-GB",
    timezoneId: "Africa/Nairobi",
    // Check the settled screen, not frames of an entrance animation (animate.css
    // and tw-animate honour this), so colour contrast is measured on final colours.
    contextOptions: { reducedMotion: "reduce" },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
