import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { fetchServiceStatus } from "@/api/serviceStatus";
import App from "@/App.vue";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";

vi.mock("@/api/serviceStatus", () => ({ fetchServiceStatus: vi.fn() }));

async function mountAt(path: string) {
  const router = createAppRouter(createMemoryHistory());
  await router.push(path);
  const wrapper = mount(App, { global: { plugins: [i18n, router] } });
  await flushPromises();
  return wrapper;
}

describe("App", () => {
  beforeEach(() => {
    vi.mocked(fetchServiceStatus).mockResolvedValue({ kind: "unavailable" });
  });

  it("offers a skip link to the main landmark", async () => {
    const wrapper = await mountAt("/");

    const skipLink = wrapper.get("a.skip-link");
    expect(skipLink.attributes("href")).toBe("#main-content");
    expect(wrapper.get("main").attributes("id")).toBe("main-content");
  });

  it("renders the home page with the development notice", async () => {
    const wrapper = await mountAt("/");

    expect(wrapper.get("h1").text()).toBe("RailSpot");
    expect(wrapper.get("footer").text()).toContain("Prototipo tecnico in sviluppo");
  });

  it("leads to the three passenger flows from the navigation and the home page", async () => {
    const wrapper = await mountAt("/");

    const targets = (selector: string) =>
      wrapper.findAll(`${selector} a`).map((link) => link.attributes("href"));
    expect(targets("nav")).toEqual(["/stazioni", "/treni", "/coincidenze"]);
    expect(targets(".flows")).toEqual(["/stazioni", "/treni", "/coincidenze"]);
    expect(wrapper.get("nav").attributes("aria-label")).toBe("Navigazione principale");
  });

  it("links every page to a privacy page that says what RailSpot keeps", async () => {
    const home = await mountAt("/");
    expect(home.get("footer a").attributes("href")).toBe("/privacy");

    const privacy = await mountAt("/privacy");

    expect(privacy.get("h1").text()).toBe("Come RailSpot tratta i dati");
    expect(document.title).toBe("Privacy · RailSpot");
    expect(privacy.text()).toContain("Nessun cookie.");
    expect(privacy.text()).toContain("al massimo 50, per non più di 24 ore");
    expect(privacy.text()).toContain("non lo scrive in alcun registro né nel database");
    expect(privacy.text()).toContain("cancellata automaticamente dopo 12 mesi");
    expect(privacy.text()).toContain("RailSpot non dichiara ancora la conformità");
  });

  it("renders a not-found page with a way back home for unknown paths", async () => {
    const wrapper = await mountAt("/binario/99");

    expect(wrapper.get("h1").text()).toBe("Pagina non trovata");
    expect(wrapper.get("main a").attributes("href")).toBe("/");
  });
});
