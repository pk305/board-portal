import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, type TestInfo } from "@playwright/test";

import { KNOWN_ISSUES } from "./known-issues";

/** Demo data only (manage.py seed_demo); never a real account. */
export const PASSWORD = process.env.E2E_PASSWORD ?? "Demo-Board-2026!";

/** WCAG 2.0, 2.1 and 2.2 level A and AA rules (document 06: WCAG 2.2 AA). */
export const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22a", "wcag22aa"];

/** Sign in through the real form (MFA is off for demo users in this suite). */
export async function signIn(page: Page, email: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Continue" }).click();
  await page.waitForURL("**/dashboard");
  await settle(page);
}

/** Wait until the screen has its data: network quiet, no loading spinners or skeletons. */
export async function settle(page: Page) {
  await page.waitForLoadState("networkidle");
  await expect(page.locator('[data-slot="skeleton"], [aria-busy="true"]')).toHaveCount(0);
  await expect(page.getByText(/^Loading/)).toHaveCount(0);
  await expect(page.getByText("Securing your session…")).toHaveCount(0);
}

/** Open a portal screen and wait for it to load. */
export async function open(page: Page, path: string) {
  await page.goto(path);
  await expect(page.locator("main#content")).toBeVisible();
  await settle(page);
}

/**
 * Run axe on the current page and fail on any WCAG A/AA violation that is not
 * a documented known issue for this journey. Known issues still found are
 * attached to the report; ones no longer found are flagged so they get removed.
 */
export async function expectNoViolations(page: Page, testInfo: TestInfo, journey: string, include?: string) {
  let builder = new AxeBuilder({ page }).withTags(WCAG_TAGS);
  if (include) builder = builder.include(include);
  const results = await builder.analyze();

  const known = KNOWN_ISSUES.filter((k) => k.journey === journey);
  const isKnown = (rule: string) => known.some((k) => k.rule === rule);
  const unexpected = results.violations.filter((v) => !isKnown(v.id));
  const stillKnown = results.violations.filter((v) => isKnown(v.id));
  const fixed = known.filter((k) => !results.violations.some((v) => v.id === k.rule));

  for (const v of stillKnown) {
    testInfo.annotations.push({ type: "known a11y issue", description: `${journey}: ${v.id} (${v.nodes.length} node(s))` });
  }
  for (const k of fixed) {
    testInfo.annotations.push({ type: "known issue no longer found", description: `${journey}: ${k.rule} - remove it from known-issues.ts` });
  }
  await testInfo.attach(`axe-${journey}.json`, { body: JSON.stringify(results.violations, null, 2), contentType: "application/json" });

  const summary = unexpected
    .map((v) => `${v.id} [${v.impact}] ${v.help}\n${v.nodes.slice(0, 5).map((n) => `    ${n.target.join(" ")}: ${n.failureSummary?.split("\n").join(" ")}`).join("\n")}`)
    .join("\n");
  expect(unexpected.map((v) => v.id), `WCAG 2.2 AA violations on "${journey}":\n${summary}`).toEqual([]);
}
