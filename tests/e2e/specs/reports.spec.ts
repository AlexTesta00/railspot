import { expect, test } from "@playwright/test";

import { NOTICE_VERSION } from "../../../apps/web/src/api/notice";
import { expectNoAxeViolations } from "../support/accessibility";
import { useSyntheticApi } from "../support/syntheticApi";

const REPORT = {
  kind: "platform",
  station_id: "alfa",
  train_number: "90001",
  track: "2",
  confirmed: true,
};

test("report the platform of a train at a station, on synthetic API answers", async ({ page }) => {
  await useSyntheticApi(page);
  await page.goto("/stazioni/alfa");

  const form = page.getByRole("region", { name: "Segnala cosa vedi" });
  await form.getByLabel("Numero del treno").fill("90001");
  await form.getByLabel("Binario, come scritto sui cartelli").fill("2");
  await form.getByRole("button", { name: "Invia la segnalazione" }).click();
  await expect(form.getByRole("alert")).toContainText("conferma di aver letto l'informativa");

  await form.getByLabel("Ho letto e invio la segnalazione in forma anonima").check();
  await form.getByRole("button", { name: "Invia la segnalazione" }).click();

  await expect(form.getByRole("status")).toHaveText(
    "Grazie: segnalazione registrata in forma anonima. Sarà cancellata il mercoledì 1 dicembre 2027.",
  );
  await expectNoAxeViolations(page);
});

test.describe("the real API without its database", () => {
  test("accepts the notice version the form shows", async ({ request }) => {
    // The notice is checked before the database is needed: the current version reaches the
    // station lookup, which answers 503 without a database; another version is refused at once.
    const current = await request.post("/api/v1/observations", {
      data: { ...REPORT, notice: NOTICE_VERSION },
    });
    const outdated = await request.post("/api/v1/observations", {
      data: { ...REPORT, notice: "2000-01-01" },
    });

    expect(current.status()).toBe(503);
    expect(outdated.status()).toBe(422);
    expect(await outdated.json()).toMatchObject({ type: "urn:railspot:problem:outdated-notice" });
  });
});
