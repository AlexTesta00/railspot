import { expect, test } from "@playwright/test";

import { expectNoAxeViolations } from "../support/accessibility";
import { useSyntheticApi } from "../support/syntheticApi";

test.describe("passenger flows on synthetic API answers", () => {
  test.beforeEach(async ({ page }) => {
    await useSyntheticApi(page);
  });

  test("find a station, read its platforms and walk between two of them", async ({ page }) => {
    await page.goto("/");
    await page.getByRole("navigation").getByRole("link", { name: "Stazioni" }).click();
    await expect(page).toHaveTitle("Stazioni · RailSpot");

    await page.getByLabel("Nome della stazione").fill("alfa");
    await page.getByRole("button", { name: "Cerca" }).click();
    await expect(page.getByRole("status")).toHaveText("Una stazione trovata.");
    await expect(page).toHaveURL("/stazioni?q=alfa");
    await expectNoAxeViolations(page);

    await page.getByRole("link", { name: "Alfa Centrale" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Alfa Centrale");
    await expect(page.getByText("Binario 2: marciapiede lungo 300 m")).toBeVisible();

    await page.getByLabel("Al binario", { exact: true }).selectOption("10");
    await page.getByLabel("Solo percorsi senza gradini").check();
    await page.getByRole("button", { name: "Calcola il percorso" }).click();
    await expect(page.getByText("Lunghezza del percorso: 183 m")).toBeVisible();
    const route = page.getByRole("region", { name: "Passo per passo" });
    await expect(route.getByRole("listitem")).toHaveText([
      "Cammina per 23 m lungo il marciapiede del binario 2",
      "Scendi le scale",
      "Cammina per 120 m nel sottopassaggio",
      "Prendi l'ascensore",
      "Cammina per 32 m lungo il marciapiede del binario 10",
      "Sei al binario 10.",
    ]);
    await expect(page.getByText("© OpenStreetMap contributors")).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("read a train run with its stops and live state", async ({ page }) => {
    await page.goto("/treni");
    await page.getByLabel("Numero del treno").fill("90001");
    await page.getByLabel("Data del viaggio").fill("2026-12-01");
    await page.getByLabel("Numero del treno").press("Enter");

    await expect(page).toHaveURL("/treni?numero=90001&data=2026-12-01");
    await expect(page.getByRole("heading", { level: 2, name: "Treno 90001" })).toBeVisible();
    await expect(page.getByText("Dati in tempo reale aggiornati un minuto fa.")).toBeVisible();
    await expect(page.getByText("partenza prevista 08:05 (+5 min)")).toBeVisible();
    await expect(page.getByText("non ferma, secondo i dati in tempo reale")).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("check the connections after a late arrival", async ({ page }) => {
    await page.goto("/coincidenze?numero=90001&data=2026-12-01&stazione=alfa&finestra=60");

    await expect(page.getByText("Stazione scelta: Alfa Centrale.")).toBeVisible();
    await expect(page.getByText("Sugli orari previsti dai dati in tempo reale")).toBeVisible();
    await expect(page.getByText(/^Arrivo previsto alle 08:45/)).toBeVisible();
    await expect(page.locator(".connection")).toHaveCount(4);
    await expect(
      page.getByText("Treno soppresso secondo i dati in tempo reale: nessuna coincidenza."),
    ).toBeVisible();
    await expect(page.getByText("Non è una garanzia.", { exact: false })).toBeVisible();
    await expectNoAxeViolations(page);
  });

  test("choose the station of a change by keyboard", async ({ page }) => {
    await page.goto("/coincidenze");

    await page.getByLabel("Nome della stazione").fill("alfa");
    await page.getByLabel("Nome della stazione").press("Enter");
    const match = page.getByRole("button", { name: "Alfa Centrale" });
    await match.focus();
    await match.press("Enter");

    await expect(page.getByText("Stazione scelta: Alfa Centrale.")).toBeVisible();
    await expectNoAxeViolations(page);
  });
});

test("read how RailSpot treats data, from the footer of any page", async ({ page }) => {
  await page.goto("/coincidenze");
  await page
    .getByRole("contentinfo")
    .getByRole("link", { name: "Privacy: come RailSpot tratta i dati" })
    .click();

  await expect(page).toHaveTitle("Privacy · RailSpot");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Come RailSpot tratta i dati");
  await expect(page.getByRole("heading", { level: 2 })).toHaveText([
    "Cosa RailSpot non raccoglie",
    "Ricerche e indirizzo IP",
    "Le segnalazioni",
    "Cosa resta da decidere",
  ]);
  await expectNoAxeViolations(page);
});

test("an unavailable service is explained, with a way to try again", async ({ page }) => {
  // The end-to-end API runs without a database: its railway resources answer 503.
  await page.goto("/stazioni?q=rimini");

  await expect(page.getByRole("alert")).toContainText(
    "Il servizio non è disponibile in questo momento. Riprova più tardi.",
  );
  await expect(page.getByRole("button", { name: "Riprova" })).toBeVisible();
  await expectNoAxeViolations(page);
});
