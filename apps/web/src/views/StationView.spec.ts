import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { coverage, platforms, station, walk } from "@/api/railspot";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";
import { COVERAGE, IMPLAUSIBLE_WALK, PLATFORMS, STATION, WALK } from "@/testing/fixtures";
import StationView from "@/views/StationView.vue";

vi.mock("@/api/railspot", () => ({
  coverage: vi.fn(),
  platforms: vi.fn(),
  station: vi.fn(),
  walk: vi.fn(),
}));

async function mountAt(path: string) {
  const router = createAppRouter(createMemoryHistory());
  await router.push(path);
  const wrapper = mount(StationView, { global: { plugins: [i18n, router] } });
  await flushPromises();
  return { wrapper, router };
}

describe("StationView", () => {
  beforeEach(() => {
    vi.mocked(station).mockResolvedValue({ kind: "ok", data: STATION });
    vi.mocked(coverage).mockResolvedValue({ kind: "ok", data: COVERAGE });
    vi.mocked(platforms).mockResolvedValue({ kind: "ok", data: PLATFORMS });
    vi.mocked(walk).mockResolvedValue({ kind: "ok", data: WALK });
  });

  it("names the station and says what RailSpot covers there", async () => {
    const { wrapper } = await mountAt("/stazioni/alfa");

    expect(station).toHaveBeenCalledWith("alfa");
    expect(wrapper.get("h1").text()).toBe("Alfa Centrale");
    const terms = wrapper.findAll("dt").map((term) => term.text());
    expect(terms).toEqual(["Orari programmati", "Dati in tempo reale"]);
    expect(wrapper.findAll("dd")[1]?.text()).toContain("Nessuna fonte disponibile.");
    expect(wrapper.text()).toContain("Situazione aggiornata a domenica 29 novembre 2026.");
  });

  it("lists the platforms in the order of their tracks, with their source", async () => {
    const { wrapper } = await mountAt("/stazioni/alfa");

    const items = wrapper.findAll(".platform-list li").map((item) => item.text());
    expect(items).toEqual([
      "Binario 2: marciapiede lungo 300 m",
      "Binario 10: marciapiede lungo 250 m",
    ]);
    expect(wrapper.text()).toContain("Fonte: openstreetmap");
    expect(wrapper.findAll(".attributions li")).toHaveLength(1);
    expect(wrapper.get("a[href='/coincidenze?stazione=alfa']").text()).toBe(
      "Cerca le coincidenze in questa stazione",
    );
  });

  it("finds the walk between two platforms, optionally step-free", async () => {
    const { wrapper } = await mountAt("/stazioni/alfa");

    await wrapper.get("#walk-to").setValue("10");
    await wrapper.get("#walk-step-free").setValue(true);
    await wrapper.get("form.walk-finder").trigger("submit");
    await flushPromises();

    expect(walk).toHaveBeenCalledWith("alfa", "2", "10", true);
    expect(wrapper.get(".walk-length").text()).toBe("Lunghezza del percorso: 183 m");
    const steps = wrapper.findAll(".walk-steps li").map((step) => step.text());
    expect(steps).toEqual(["2 scale", "Nessuna scala mobile", "Un ascensore"]);
  });

  it.each([
    ["10", "Nessun passo: i binari 2 e 10 sono sullo stesso marciapiede."],
    ["2", "Sei già al binario 2: non c'è nessun passo da fare."],
  ])("says when the walk to track %s has no step", async (to, message) => {
    const value = { length_m: 0, stairs: 0, escalators: 0, lifts: 0, steps: [], points: [] };
    vi.mocked(walk).mockResolvedValue({
      kind: "ok",
      data: { ...WALK, to_track: to, path: { ...WALK.path, value } },
    });
    const { wrapper } = await mountAt("/stazioni/alfa");

    await wrapper.get("form.walk-finder").trigger("submit");
    await flushPromises();

    expect(wrapper.find(".walk-route").exists()).toBe(false);
    expect(wrapper.text()).toContain(message);
  });

  it("says why a walk or the platforms are unknown", async () => {
    vi.mocked(platforms).mockResolvedValueOnce({
      kind: "ok",
      data: {
        ...PLATFORMS,
        platforms: { value: null, unknown_reason: "No OpenStreetMap extract." },
      },
    });
    const without = await mountAt("/stazioni/alfa");
    expect(without.wrapper.text()).toContain("I binari di questa stazione non sono disponibili.");
    expect(without.wrapper.get("[aria-labelledby=platforms-heading] [lang=en]").text()).toBe(
      "No OpenStreetMap extract.",
    );
    expect(without.wrapper.find("form.walk-finder").exists()).toBe(false);

    const none = { value: null, unknown_reason: "No walk." };
    vi.mocked(walk).mockResolvedValueOnce({
      kind: "ok",
      data: { ...WALK, path: none, check: none },
    });
    const { wrapper } = await mountAt("/stazioni/alfa");
    await wrapper.get("form.walk-finder").trigger("submit");
    await flushPromises();
    expect(wrapper.text()).toContain("Nessun percorso a piedi noto tra questi due binari.");
    expect(wrapper.find("[aria-labelledby=walk-heading] .provenance-note").exists()).toBe(false);
  });

  it("withholds a walk the map makes implausible, and says why", async () => {
    vi.mocked(walk).mockResolvedValueOnce({ kind: "ok", data: IMPLAUSIBLE_WALK });
    const { wrapper } = await mountAt("/stazioni/alfa");

    await wrapper.get("form.walk-finder").trigger("submit");
    await flushPromises();

    expect(wrapper.text()).toContain(
      "La mappa dà un percorso di 3578 m tra due marciapiedi distanti 177 m: è oltre i 932 m di " +
        "un percorso credibile, quindi non lo mostriamo. Probabilmente nella mappa manca un " +
        "collegamento: segui le indicazioni in stazione.",
    );
    expect(wrapper.find(".walk-route").exists()).toBe(false);
    expect(wrapper.find(".walk-length").exists()).toBe(false);
    expect(wrapper.get("[role=status] [lang=en]").text()).toBe(
      IMPLAUSIBLE_WALK.path.unknown_reason,
    );
    expect(wrapper.get("[aria-labelledby=walk-heading] .provenance-note").text()).toContain(
      "Fonte: openstreetmap",
    );
  });

  it("says when the station is not in the catalogue", async () => {
    vi.mocked(station).mockResolvedValueOnce({ kind: "not-found" });

    const { wrapper } = await mountAt("/stazioni/atlantide");

    expect(wrapper.get("h1").text()).toBe("Stazione");
    expect(wrapper.get("[role=alert]").text()).toBe(
      "Questa stazione non è nel catalogo di RailSpot.",
    );
  });

  it("loads again when the service was unavailable or the station changes", async () => {
    vi.mocked(station).mockResolvedValueOnce({ kind: "unavailable" });
    const { wrapper, router } = await mountAt("/stazioni/alfa");

    await wrapper.get("[role=alert] button").trigger("click");
    await flushPromises();
    expect(wrapper.get("h1").text()).toBe("Alfa Centrale");

    await router.push("/stazioni/beta");
    await flushPromises();
    expect(station).toHaveBeenLastCalledWith("beta");
  });

  it("lets an unavailable walk be asked again", async () => {
    vi.mocked(walk).mockResolvedValueOnce({ kind: "unavailable" });
    const { wrapper } = await mountAt("/stazioni/alfa");

    await wrapper.get("form.walk-finder").trigger("submit");
    await flushPromises();
    await wrapper.get("[aria-labelledby=walk-heading] [role=alert] button").trigger("click");
    await flushPromises();

    expect(walk).toHaveBeenCalledTimes(2);
    expect(wrapper.get(".walk-length").text()).toBe("Lunghezza del percorso: 183 m");
  });
});
