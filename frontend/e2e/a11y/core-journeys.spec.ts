import { expect, test, type Page } from "@playwright/test";

import { expectNoViolations, open, signIn } from "./helpers";

/**
 * WCAG 2.2 AA on core journeys (documents 01, 04 and 06). The journeys follow
 * the UAT scripts in document 06: sign-in with MFA, meeting lifecycle and pack
 * publication, conflict declaration and recusal, e-voting and circular
 * resolutions, minutes approval, filing reminders, plus the screens each
 * journey passes through (dashboard, papers, approvals, risk reporting).
 *
 * Each test signs in afresh: refresh tokens rotate, so a shared saved session
 * would trip the API's token-reuse protection.
 */

const COSEC = "cosec@demo.local";
const DIRECTOR = "director1@demo.local";

/** Follow the first link to a detail screen under `prefix` (e.g. "/meetings/"). */
async function openFirstDetail(page: Page, prefix: string, rowText?: string) {
  const scope = rowText ? page.getByRole("row").filter({ hasText: rowText }) : page.locator("main#content");
  const link = scope.locator(`a[href^="${prefix}"]`).first();
  await expect(link).toBeVisible();
  const href = await link.getAttribute("href");
  await open(page, href!);
}

test.describe("signed out", () => {
  test("sign-in page", async ({ page }, testInfo) => {
    await page.goto("/login");
    await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
    await expectNoViolations(page, testInfo, "sign-in");
  });

  test("sign-in error message", async ({ page }, testInfo) => {
    await page.goto("/login");
    await page.getByLabel("Email").fill("nobody@demo.local");
    await page.getByLabel("Password").fill("wrong-password-123");
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(page.getByRole("alert").first()).toBeVisible();
    await expectNoViolations(page, testInfo, "sign-in-error");
  });
});

test.describe("company secretary", () => {
  test.beforeEach(async ({ page }) => {
    await signIn(page, COSEC);
  });

  test("dashboard", async ({ page }, testInfo) => {
    await expectNoViolations(page, testInfo, "cosec-dashboard");
  });

  test("meetings list and meeting detail (agenda and pack)", async ({ page }, testInfo) => {
    await open(page, "/meetings");
    await expectNoViolations(page, testInfo, "meetings-list");
    await openFirstDetail(page, "/meetings/", "BRD/DEMO/Q4");
    await expectNoViolations(page, testInfo, "meeting-detail");
  });

  test("schedule a meeting (dialog)", async ({ page }, testInfo) => {
    await open(page, "/meetings");
    await page.getByRole("button", { name: /new meeting|schedule/i }).first().click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await expectNoViolations(page, testInfo, "new-meeting-dialog");
  });

  test("documents", async ({ page }, testInfo) => {
    await open(page, "/documents");
    await expectNoViolations(page, testInfo, "documents");
  });

  test("approvals inbox and detail", async ({ page }, testInfo) => {
    await open(page, "/approvals");
    await expectNoViolations(page, testInfo, "approvals");
    const detail = page.locator('main#content a[href^="/approvals/"]').first();
    if (await detail.count()) {
      await open(page, (await detail.getAttribute("href"))!);
      await expectNoViolations(page, testInfo, "approval-detail");
    }
  });

  test("resolutions list and detail", async ({ page }, testInfo) => {
    await open(page, "/resolutions");
    await expectNoViolations(page, testInfo, "resolutions-list");
    await openFirstDetail(page, "/resolutions/");
    await expectNoViolations(page, testInfo, "resolution-detail");
  });

  test("compliance (filings, policies, conflicts)", async ({ page }, testInfo) => {
    await open(page, "/compliance");
    await expectNoViolations(page, testInfo, "compliance");
  });

  test("risk overview", async ({ page }, testInfo) => {
    await open(page, "/risk");
    await expectNoViolations(page, testInfo, "risk");
  });

  test("action items", async ({ page }, testInfo) => {
    await open(page, "/actions");
    await expectNoViolations(page, testInfo, "actions");
  });
});

test.describe("director", () => {
  test.beforeEach(async ({ page }) => {
    await signIn(page, DIRECTOR);
  });

  test("dashboard", async ({ page }, testInfo) => {
    await expectNoViolations(page, testInfo, "director-dashboard");
  });

  test("board pack for the next meeting", async ({ page }, testInfo) => {
    await open(page, "/meetings");
    await openFirstDetail(page, "/meetings/", "BRD/DEMO/Q4");
    await expectNoViolations(page, testInfo, "director-meeting-detail");
  });

  test("resolutions and voting", async ({ page }, testInfo) => {
    await open(page, "/resolutions");
    await expectNoViolations(page, testInfo, "director-resolutions");
    await openFirstDetail(page, "/resolutions/");
    await expectNoViolations(page, testInfo, "director-resolution-detail");
  });

  test("compliance (declare a conflict, attest policies)", async ({ page }, testInfo) => {
    await open(page, "/compliance");
    await expectNoViolations(page, testInfo, "director-compliance");
  });

  test("evaluations", async ({ page }, testInfo) => {
    await open(page, "/evaluations");
    await expectNoViolations(page, testInfo, "evaluations");
  });

  test("profile and MFA set-up", async ({ page }, testInfo) => {
    await open(page, "/profile");
    await expectNoViolations(page, testInfo, "profile");
  });
});

test.describe("keyboard", () => {
  test("skip link is the first tab stop and moves focus to the main content", async ({ page }) => {
    await signIn(page, DIRECTOR);
    await page.keyboard.press("Tab");
    const skip = page.getByRole("link", { name: "Skip to main content" });
    await expect(skip).toBeFocused();
    await expect(skip).toBeVisible(); // visible when focused (WCAG 2.4.7)
    await page.keyboard.press("Enter");
    await expect(page.locator("main#content")).toBeFocused();
  });

  test("dialogs trap focus and close with Escape", async ({ page }) => {
    await signIn(page, COSEC);
    await open(page, "/meetings");
    const trigger = page.getByRole("button", { name: /new meeting|schedule/i }).first();
    await trigger.click();
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    for (let i = 0; i < 15; i++) {
      await page.keyboard.press("Tab");
      expect(await dialog.evaluate((d) => d.contains(document.activeElement))).toBe(true);
    }
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect(trigger).toBeFocused(); // focus returns to the trigger
  });
});
