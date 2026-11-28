import { expect, test } from "@playwright/test";

test("unknown addresses show a not-found page with a way back home", async ({ page }) => {
  await page.goto("/binario/99");

  await expect(page).toHaveTitle("Pagina non trovata · RailSpot");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Pagina non trovata");

  await page.getByRole("link", { name: "Torna alla pagina iniziale" }).click();

  await expect(page).toHaveURL("/");
  await expect(page.getByRole("heading", { level: 1, name: "RailSpot" })).toBeVisible();
});
