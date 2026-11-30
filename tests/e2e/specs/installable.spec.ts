import { expect, test } from "@playwright/test";

interface Manifest {
  readonly name: string;
  readonly lang: string;
  readonly display: string;
  readonly start_url: string;
  readonly icons: readonly { readonly src: string; readonly purpose: string }[];
}

test("browsers can install the application", async ({ page, request }) => {
  await page.goto("/");
  await expect(page.locator('link[rel="manifest"]')).toHaveAttribute(
    "href",
    "/manifest.webmanifest",
  );

  const response = await request.get("/manifest.webmanifest");
  const manifest = (await response.json()) as Manifest;

  expect(manifest).toMatchObject({ name: "RailSpot", lang: "it", display: "standalone" });
  expect(manifest.start_url).toBe("/");
  expect(manifest.icons.map((icon) => icon.purpose)).toContain("maskable");
  for (const icon of manifest.icons) {
    const file = await request.get(icon.src);
    expect(file.headers()["content-type"]).toBe("image/png");
  }
});

test.describe("without a network", () => {
  test.use({ serviceWorkers: "allow" });

  test("the application opens and the last answers come with the time they were kept", async ({
    page,
    context,
  }) => {
    await page.goto("/");
    await page.evaluate(async () => {
      await navigator.serviceWorker.ready;
    });
    await page.reload();
    await expect
      .poll(() => page.evaluate(() => navigator.serviceWorker.controller !== null))
      .toBe(true);

    const read = () =>
      page.evaluate(async () => {
        const response = await fetch("/api/v1/live-feeds");
        return {
          status: response.status,
          savedAt: response.headers.get("X-RailSpot-Saved-At"),
          body: (await response.json()) as unknown,
        };
      });

    expect(await read()).toEqual({ status: 200, savedAt: null, body: { feeds: [] } });

    await context.setOffline(true);
    try {
      const kept = await read();
      expect(kept.status).toBe(200);
      expect(kept.body).toEqual({ feeds: [] });
      expect(kept.savedAt).not.toBeNull();

      await page.reload();
      await expect(page.getByRole("heading", { level: 1 })).toHaveText("RailSpot");
      await expect(page.getByText("Servizio non raggiungibile")).toBeVisible();
    } finally {
      await context.setOffline(false);
    }
  });
});
