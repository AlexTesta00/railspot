import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { E2E_RELEASE_VERSION } from "../playwright.config";

const WCAG_22_AA_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];

test.describe("home page", () => {
  test("presents RailSpot and the live API status without console errors", async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on("console", (message) => {
      if (message.type() === "error") {
        consoleErrors.push(message.text());
      }
    });

    await page.goto("/");

    await expect(page).toHaveTitle("RailSpot");
    await expect(page.getByRole("heading", { level: 1, name: "RailSpot" })).toBeVisible();
    await expect(page.getByRole("status")).toHaveText(
      `Servizio operativo (versione ${E2E_RELEASE_VERSION}).`,
    );
    expect(consoleErrors).toEqual([]);
  });

  test("explains when the API cannot be reached", async ({ page }) => {
    await page.route("**/health", (route) => route.abort("connectionrefused"));

    await page.goto("/");

    await expect(page.getByRole("status")).toHaveText(
      "Servizio non raggiungibile. Riprova più tardi.",
    );
  });

  test("lets keyboard users skip to the main content", async ({ page }) => {
    await page.goto("/");

    await page.keyboard.press("Tab");
    const skipLink = page.getByRole("link", { name: "Vai al contenuto principale" });
    await expect(skipLink).toBeFocused();
    await skipLink.press("Enter");

    await expect(page.locator("#main-content")).toBeFocused();
  });

  test("has no automatically detectable WCAG 2.2 A or AA violations", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("status")).toContainText("Servizio operativo");

    const results = await new AxeBuilder({ page }).withTags(WCAG_22_AA_TAGS).analyze();

    expect(results.violations).toEqual([]);
  });
});
