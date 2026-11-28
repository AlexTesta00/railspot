import { describe, expect, it } from "vitest";
import { createMemoryHistory } from "vue-router";

import italianMessages from "@/locales/it.json";
import { createAppRouter, routes } from "@/router";

describe("router", () => {
  it("gives every route a document title defined in the Italian catalogue", () => {
    const definedTitles = Object.keys(italianMessages.pageTitle);

    for (const route of routes) {
      expect(definedTitles).toContain(route.meta?.title);
    }
  });

  it("updates the document title after each navigation", async () => {
    const router = createAppRouter(createMemoryHistory());

    await router.push("/");
    expect(document.title).toBe("RailSpot");

    await router.push("/percorso/inesistente");
    expect(router.currentRoute.value.name).toBe("not-found");
    expect(document.title).toBe("Pagina non trovata · RailSpot");
  });
});
