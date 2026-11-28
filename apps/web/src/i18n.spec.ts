import { describe, expect, it } from "vitest";
import { isRef } from "vue";

import { i18n } from "@/i18n";

describe("i18n", () => {
  it("runs in Composition API mode, as configured by the compile-time flags", () => {
    // The global composer exposes reactive refs; legacy mode would expose plain strings.
    expect(isRef(i18n.global.locale)).toBe(true);
  });

  it("uses Italian as the active and fallback locale", () => {
    expect(i18n.global.locale.value).toBe("it");
    expect(i18n.global.fallbackLocale.value).toBe("it");
  });

  it("resolves messages from the Italian catalogue", () => {
    expect(i18n.global.t("pageTitle.notFound")).toBe("Pagina non trovata · RailSpot");
  });
});
