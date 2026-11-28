import { expect, test } from "@playwright/test";

test.describe("WikiPulse dashboard", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto("/");
  });

  test("connects to the backend and shows live data flowing through", async ({ page }) => {
    await expect(page.getByTestId("connection-status")).toHaveText(/Live/, { timeout: 15_000 });
    await expect(page.getByTestId("live-feed-item").first()).toBeVisible({ timeout: 20_000 });
    await expect(page.getByTestId("stat-edits-per-minute-value")).not.toHaveText("0", {
      timeout: 20_000,
    });
  });

  test("filtering by wiki narrows the feed to that wiki only", async ({ page }) => {
    await expect(page.getByTestId("live-feed-item").first()).toBeVisible({ timeout: 20_000 });

    await page.getByTestId("wiki-filter-trigger").click();
    const specificWikiOption = page
      .locator('[data-testid^="wiki-option-"]:not([data-testid="wiki-option-all"])')
      .first();
    const chosenWiki = (await specificWikiOption.textContent())?.trim();
    await specificWikiOption.click();

    await expect(page.getByTestId("live-feed-item").first()).toBeVisible({ timeout: 10_000 });
    const wikiTags = page.locator(".live-feed__wiki-tag");
    const count = await wikiTags.count();
    expect(count).toBeGreaterThan(0);
    for (let i = 0; i < count; i++) {
      await expect(wikiTags.nth(i)).toHaveText(chosenWiki ?? "");
    }
  });

  test("theme toggle switches the page into dark mode and back", async ({ page }) => {
    const html = page.locator("html");
    await expect(html).not.toHaveAttribute("data-theme", "dark");

    await page.getByTestId("theme-toggle").click();
    await expect(html).toHaveAttribute("data-theme", "dark");

    await page.getByTestId("theme-toggle").click();
    await expect(html).toHaveAttribute("data-theme", "light");
  });

  test("pausing the live feed shows a paused banner until resumed", async ({ page }) => {
    await expect(page.getByTestId("live-feed-item").first()).toBeVisible({ timeout: 20_000 });

    await page.getByTestId("feed-pause-button").click();
    await expect(page.getByTestId("feed-paused-banner")).toBeVisible();

    await page.getByTestId("feed-pause-button").click();
    await expect(page.getByTestId("feed-paused-banner")).toBeHidden();
  });
});
