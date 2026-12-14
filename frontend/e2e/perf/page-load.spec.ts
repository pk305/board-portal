import { expect, test, type Page, type TestInfo } from "@playwright/test";

import { open, PASSWORD, settle } from "../a11y/helpers";

/**
 * Page load on a 10 Mbps link (documents 01 and 04, "Performance": pages load
 * in under 3 seconds for 95% of requests on a 10 Mbps link; document 06,
 * "Performance test").
 *
 * Chromium's network emulation limits every request to 10 Mbps down, 5 Mbps
 * up, with a 30 ms round trip (hosting in Kenya, document 04 P3). Each screen
 * is timed from navigation until its data is on screen (network idle, no
 * skeletons or spinners), so the time includes the API. Every sample must be
 * under the budget, which is stricter than the 95th percentile in the target.
 *
 * The suite also records the bytes transferred per screen: at 10 Mbps
 * (1.25 MB/s) the first visit, with an empty cache, must stay well under the
 * 3.75 MB the budget allows.
 *
 * Paper opening (under 5 seconds) needs object storage and is measured in
 * staging; see README.md.
 */

const PAGE_BUDGET_MS = 3_000;
const FIRST_VISIT_BUDGET_BYTES = 2_500_000;
const DIRECTOR = "director1@demo.local";
const COSEC = "cosec@demo.local";

async function throttle(page: Page) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: 30,
    downloadThroughput: (10 * 1_000_000) / 8,
    uploadThroughput: (5 * 1_000_000) / 8,
  });
}

/** Bytes over the wire for the current document and everything it loaded. */
async function transferredBytes(page: Page): Promise<number> {
  return page.evaluate(() =>
    performance
      .getEntriesByType("navigation")
      .concat(performance.getEntriesByType("resource"))
      .reduce((sum, e) => sum + ((e as PerformanceResourceTiming).transferSize || 0), 0),
  );
}

type Sample = { screen: string; ms: number; bytes: number };

async function timed(page: Page, screen: string, go: () => Promise<void>): Promise<Sample> {
  const started = Date.now();
  await go();
  const ms = Date.now() - started;
  return { screen, ms, bytes: await transferredBytes(page) };
}

async function report(testInfo: TestInfo, samples: Sample[]) {
  const table = samples.map((s) => `${s.screen.padEnd(28)} ${String(s.ms).padStart(6)} ms ${String(s.bytes).padStart(9)} B`).join("\n");
  console.log(`\n${testInfo.title}\n${table}`);
  await testInfo.attach("page-load.json", { body: JSON.stringify(samples, null, 2), contentType: "application/json" });
  for (const s of samples) {
    expect.soft(s.ms, `${s.screen}: ${s.ms} ms on 10 Mbps (budget ${PAGE_BUDGET_MS} ms)`).toBeLessThanOrEqual(PAGE_BUDGET_MS);
  }
}

/** Sign in on the throttled link; returns the timing of the sign-in page and of the dashboard after it. */
async function signInTimed(page: Page, email: string): Promise<Sample[]> {
  const login = await timed(page, "sign-in (first visit)", async () => {
    await page.goto("/login");
    await expect(page.getByRole("button", { name: "Continue" })).toBeEnabled();
  });
  expect(login.bytes, `first visit transferred ${login.bytes} bytes`).toBeLessThanOrEqual(FIRST_VISIT_BUDGET_BYTES);
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  const dashboard = await timed(page, "dashboard (after sign-in)", async () => {
    await page.getByRole("button", { name: "Continue" }).click();
    await page.waitForURL("**/dashboard");
    await settle(page);
  });
  return [login, dashboard];
}

test.describe("10 Mbps page load", () => {
  test.beforeEach(async ({ page }) => {
    await throttle(page);
  });

  test("director: dashboard, meetings, board pack, papers, resolutions, compliance", async ({ page }, testInfo) => {
    const samples = await signInTimed(page, DIRECTOR);
    for (const [screen, path] of [
      ["dashboard (reload)", "/dashboard"],
      ["meetings", "/meetings"],
      ["documents", "/documents"],
      ["resolutions", "/resolutions"],
      ["compliance", "/compliance"],
      ["risk", "/risk"],
      ["evaluations", "/evaluations"],
    ] as const) {
      samples.push(await timed(page, screen, () => open(page, path)));
    }
    // The upcoming board meeting with its published pack.
    await open(page, "/meetings");
    const href = await page.getByRole("row").filter({ hasText: "BRD/DEMO/Q4" }).locator('a[href^="/meetings/"]').first().getAttribute("href");
    samples.push(await timed(page, "meeting detail (pack)", () => open(page, href!)));
    await report(testInfo, samples);
  });

  test("company secretary: approvals, meetings, documents, compliance", async ({ page }, testInfo) => {
    const samples = await signInTimed(page, COSEC);
    for (const [screen, path] of [
      ["approvals inbox", "/approvals"],
      ["meetings", "/meetings"],
      ["documents", "/documents"],
      ["compliance", "/compliance"],
      ["actions", "/actions"],
    ] as const) {
      samples.push(await timed(page, screen, () => open(page, path)));
    }
    await report(testInfo, samples);
  });
});
