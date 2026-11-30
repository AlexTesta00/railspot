import { expect, test } from "@playwright/test";

import { useSyntheticApi } from "../support/syntheticApi";

/** Every page, on synthetic API answers, with the heading it shows once its answer arrived. */
const PAGES: readonly (readonly [string, string])[] = [
  ["/", "RailSpot"],
  ["/stazioni?q=alfa", "Cerca una stazione"],
  ["/stazioni/alfa", "Alfa Centrale"],
  ["/treni?numero=90001&data=2026-12-01", "Cerca un treno"],
  [
    "/coincidenze?numero=90001&data=2026-12-01&stazione=alfa&finestra=60",
    "Coincidenze dopo un arrivo",
  ],
  ["/privacy", "Come RailSpot tratta i dati"],
];

// WCAG 2.2 success criterion 1.4.10: content reflows at 320 CSS px without scrolling sideways.
test.describe("layout at 320 CSS pixels", () => {
  test.use({ viewport: { width: 320, height: 640 } });

  for (const [path, heading] of PAGES) {
    test(`${path} reflows without horizontal scrolling`, async ({ page }) => {
      await useSyntheticApi(page);
      await page.goto(path);
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(heading);
      // Every answer of the page has arrived once no loading state is left.
      await expect(page.getByText("Caricamento in corso…")).toHaveCount(0);

      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );

      expect(overflow).toBeLessThanOrEqual(0);
    });
  }
});
