import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { stationsNamed } from "@/api/railspot";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";
import { OSM_CREDIT, syntheticStation } from "@/testing/fixtures";
import StationSearchView from "@/views/StationSearchView.vue";

vi.mock("@/api/railspot", () => ({ stationsNamed: vi.fn() }));

async function mountAt(path: string) {
  const router = createAppRouter(createMemoryHistory());
  await router.push(path);
  const wrapper = mount(StationSearchView, { global: { plugins: [i18n, router] } });
  await flushPromises();
  return { wrapper, router };
}

describe("StationSearchView", () => {
  beforeEach(() => {
    vi.mocked(stationsNamed).mockResolvedValue({
      kind: "ok",
      data: {
        results: [{ station: syntheticStation(), distance_m: null }],
        attributions: [OSM_CREDIT],
      },
    });
  });

  it("asks for a name before searching", async () => {
    const { wrapper } = await mountAt("/stazioni");

    expect(wrapper.get("h1").text()).toBe("Cerca una stazione");
    expect(wrapper.get("label").text()).toBe("Nome della stazione");
    expect(stationsNamed).not.toHaveBeenCalled();
  });

  it("searches the name of the address and links each station", async () => {
    const { wrapper } = await mountAt("/stazioni?q=alfa");

    expect(stationsNamed).toHaveBeenCalledWith("alfa");
    expect(wrapper.get("input").element.value).toBe("alfa");
    expect(wrapper.get("[role=status]").text()).toBe("Una stazione trovata.");
    const link = wrapper.get(".station-list a");
    expect(link.text()).toBe("Alfa Centrale");
    expect(link.attributes("href")).toBe("/stazioni/alfa");
    expect(wrapper.get(".badge").text()).toBe("stazione pilota");
    expect(wrapper.text()).toContain("© OpenStreetMap contributors");
  });

  it("puts a new search in the address", async () => {
    const { wrapper, router } = await mountAt("/stazioni");

    await wrapper.get("input").setValue("  beta ");
    await wrapper.get("form").trigger("submit");
    await flushPromises();

    expect(router.currentRoute.value.query).toEqual({ q: "beta" });
    expect(stationsNamed).toHaveBeenCalledWith("beta");
  });

  it("repeats the same search when submitted again", async () => {
    const { wrapper } = await mountAt("/stazioni?q=alfa");

    await wrapper.get("form").trigger("submit");
    await flushPromises();

    expect(stationsNamed).toHaveBeenCalledTimes(2);
  });

  it("explains a name that is too short, without searching", async () => {
    const { wrapper } = await mountAt("/stazioni");

    await wrapper.get("input").setValue("a");
    await wrapper.get("form").trigger("submit");

    expect(wrapper.get("[role=alert]").text()).toBe("Scrivi almeno 2 lettere o cifre del nome.");
    expect(wrapper.get("input").attributes("aria-invalid")).toBe("true");
    expect(stationsNamed).not.toHaveBeenCalled();
  });

  it("says when no station has the name, and lets an unavailable search be retried", async () => {
    vi.mocked(stationsNamed).mockResolvedValueOnce({
      kind: "ok",
      data: { results: [], attributions: [] },
    });
    const empty = await mountAt("/stazioni?q=zeta");
    expect(empty.wrapper.get("[role=status]").text()).toBe(
      "Nessuna stazione trovata con questo nome.",
    );

    vi.mocked(stationsNamed).mockResolvedValueOnce({ kind: "unavailable" });
    const { wrapper } = await mountAt("/stazioni?q=alfa");
    await wrapper.get("button[type=button]").trigger("click");
    await flushPromises();

    expect(stationsNamed).toHaveBeenCalledTimes(3);
    expect(wrapper.get(".station-list a").text()).toBe("Alfa Centrale");
  });
});
