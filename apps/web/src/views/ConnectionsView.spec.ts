import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { connections, station, stationsNamed } from "@/api/railspot";
import { todayInItaly } from "@/format";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";
import {
  arrival,
  connectionAnswer,
  departure,
  FRESH_LIVE,
  LIVE_ARRIVAL,
  STATION,
} from "@/testing/fixtures";
import ConnectionsView from "@/views/ConnectionsView.vue";

vi.mock("@/api/railspot", () => ({
  connections: vi.fn(),
  station: vi.fn(),
  stationsNamed: vi.fn(),
}));

const ASKED = "/coincidenze?numero=90001&data=2026-12-01&stazione=alfa&finestra=60";

async function mountAt(path: string) {
  const router = createAppRouter(createMemoryHistory());
  await router.push(path);
  const wrapper = mount(ConnectionsView, { global: { plugins: [i18n, router] } });
  await flushPromises();
  return { wrapper, router };
}

function texts(wrapper: Awaited<ReturnType<typeof mountAt>>["wrapper"], selector: string) {
  return wrapper.findAll(selector).map((node) => node.text().replace(/\s+/g, " "));
}

describe("ConnectionsView", () => {
  beforeEach(() => {
    vi.mocked(connections).mockResolvedValue({
      kind: "ok",
      data: connectionAnswer([LIVE_ARRIVAL]),
    });
    vi.mocked(station).mockResolvedValue({ kind: "ok", data: STATION });
    vi.mocked(stationsNamed).mockResolvedValue({
      kind: "ok",
      data: { results: [{ station: STATION.station, distance_m: null }], attributions: [] },
    });
  });

  it("asks for the train, the date, the station and the window", async () => {
    const { wrapper } = await mountAt("/coincidenze");

    expect(wrapper.get("h1").text()).toBe("Coincidenze dopo un arrivo");
    expect(wrapper.get<HTMLInputElement>("#connection-date").element.value).toBe(todayInItaly());
    expect(wrapper.get("legend").text()).toBe("Stazione di cambio");
    expect(wrapper.get<HTMLSelectElement>("#connection-window").element.value).toBe("60");
    expect(connections).not.toHaveBeenCalled();
  });

  it("lets the passenger find and choose the station, then puts the search in the address", async () => {
    const { wrapper, router } = await mountAt("/coincidenze");

    await wrapper.get("#connection-station").setValue("al");
    await wrapper.get(".station-picker > button").trigger("click");
    await flushPromises();
    await wrapper.get(".station-picker__matches button").trigger("click");
    expect(wrapper.get(".station-picker__chosen").text()).toContain(
      "Stazione scelta: Alfa Centrale.",
    );

    await wrapper.get("#connection-number").setValue("90001");
    await wrapper.get("#connection-date").setValue("2026-12-01");
    await wrapper.get("#connection-window").setValue("30");
    await wrapper.get("form").trigger("submit");
    await flushPromises();

    expect(stationsNamed).toHaveBeenCalledWith("al");
    expect(router.currentRoute.value.query).toEqual({
      numero: "90001",
      data: "2026-12-01",
      stazione: "alfa",
      finestra: "30",
    });
    expect(connections).toHaveBeenCalledWith("90001", "2026-12-01", "alfa", 30);
  });

  it("shows the windows on fresh live times, the walks, the margins and the states", async () => {
    const { wrapper } = await mountAt(ASKED);

    expect(station).toHaveBeenCalledWith("alfa");
    expect(wrapper.get(".notice").text()).toContain("Sugli orari previsti dai dati in tempo reale");
    expect(wrapper.get("[lang=en]").text()).toBe("On schedule only: synthetic notice.");
    expect(wrapper.get("h2").text()).toBe("Treno 90001 in arrivo a Alfa Centrale alle 08:20");
    expect(wrapper.get(".arrival > p strong").text()).toBe(
      "Arrivo previsto alle 08:45, secondo i dati in tempo reale: le finestre partono da qui.",
    );
    expect(texts(wrapper, ".connection__train")).toEqual([
      "Treno 90003 · S99 · per Beta",
      "Treno 90009 · S99 · per Beta",
      "Treno 90005 · S99 · per Beta",
      "Treno 90007 · S99 · per Beta",
    ]);
    const [late, cancelled, mixed, reached] = wrapper.findAll(".connection");
    expect(late?.text()).toContain(
      "Partenza programmata alle 08:24, prevista alle 08:31 secondo i dati in tempo reale",
    );
    expect(late?.text()).toContain(
      "Tempo per il cambio: -14 min con gli orari previsti (4 min secondo l'orario)",
    );
    expect(late?.get(".connection__state").text()).toBe(
      "Troppo stretta. Non basta nemmeno tra i binari più vicini al passo più veloce.",
    );
    expect(cancelled?.text()).toContain(
      "Treno soppresso secondo i dati in tempo reale: nessuna coincidenza.",
    );
    expect(cancelled?.find(".connection__walk").exists()).toBe(false);
    expect(texts(wrapper, ".connection:nth-child(3) .connection__walk li")).toEqual([
      "A piedi: da 0 a 601 m, secondo i binari",
      "Tempo a piedi: da 0 a 11 min",
      "Margine: da -7 a 4 min",
    ]);
    expect(mixed?.text()).toContain("Partenza alle 08:50");
    expect(mixed?.get(".connection__state").text()).toContain(
      "Dipende. Secondo i binari e il passo",
    );
    expect(reached?.get(".connection__state").text()).toContain("Ci sta. Basta anche");
    expect(reached?.get(".connection__state").text()).toContain("Non è una garanzia.");
    expect(reached?.text()).toContain(
      "Per 2 coppie di binari la mappa non mostra un percorso a piedi.",
    );
    expect(reached?.text()).toContain(
      "Per 3 coppie di binari il percorso della mappa non è credibile ed è escluso dal calcolo.",
    );
    expect(mixed?.text()).not.toContain("non è credibile");
    expect(wrapper.text()).toContain("Passo ipotizzato: da 3,2 a 4,4 km/h");
    expect(wrapper.text()).toContain("Fonte: fhwa-mutcd");
    expect(wrapper.text()).toContain("Synthetic timetable credit");
  });

  it("says when an arrival is ruled out, has no departure, or keeps its schedule", async () => {
    vi.mocked(connections).mockResolvedValueOnce({
      kind: "ok",
      data: connectionAnswer([
        arrival({
          live: {
            ...FRESH_LIVE,
            value: { freshness: "fresh", age_s: 60, cancelled: true, call: null },
          },
          arrival: { instant: null, basis: "live" },
        }),
        arrival({
          live: {
            ...FRESH_LIVE,
            value: { freshness: "fresh", age_s: 60, cancelled: false, call: null },
          },
          arrival: { instant: null, basis: "live" },
        }),
        arrival(),
        arrival({
          live: {
            ...FRESH_LIVE,
            value: { freshness: "stale", age_s: 600, cancelled: false, call: null },
          },
          connections: [
            departure("90011", "2026-12-01T07:30:00Z", {
              assessment: { value: null, unknown_reason: "The walk cannot be assessed." },
            }),
          ],
        }),
      ]),
    });

    const { wrapper } = await mountAt(ASKED);

    const sections = wrapper.findAll(".arrival");
    expect(wrapper.get(".notice").text()).toContain("Sugli orari previsti");
    expect(sections[0]?.text()).toContain("Il treno è soppresso secondo i dati in tempo reale");
    expect(sections[1]?.text()).toContain("Il treno non ferma in questa stazione");
    expect(sections[2]?.text()).toContain("Nessun dato in tempo reale sull'arrivo");
    expect(sections[2]?.get("[role=status]").text()).toBe(
      "Nessuna partenza nei 60 minuti dopo l'arrivo.",
    );
    expect(sections[3]?.text()).toContain("I dati in tempo reale sull'arrivo non sono aggiornati");
    expect(sections[3]?.text()).toContain(
      "Il percorso a piedi non è valutabile in questa stazione.",
    );
    expect(sections[3]?.text()).toContain("Tempo per il cambio: 4 min");
  });

  it("explains an answer on schedule only, and a train that does not stop at the station", async () => {
    vi.mocked(connections).mockResolvedValueOnce({
      kind: "ok",
      data: connectionAnswer([arrival()]),
    });
    const onSchedule = await mountAt(ASKED);
    expect(onSchedule.wrapper.get(".notice").text()).toContain("Solo sugli orari programmati");

    vi.mocked(connections).mockResolvedValueOnce({ kind: "ok", data: connectionAnswer([]) });
    const { wrapper } = await mountAt(ASKED);
    expect(wrapper.get("[role=status]").text()).toBe(
      "Il treno 90001 non ferma a Alfa Centrale martedì 1 dicembre 2026 secondo gli orari importati.",
    );
  });

  it("checks the number, the date and the station before searching", async () => {
    const { wrapper } = await mountAt("/coincidenze");

    await wrapper.get("#connection-number").setValue("9 0");
    await wrapper.get("form").trigger("submit");
    expect(wrapper.get("[role=alert]").text()).toContain("solo lettere e cifre");

    await wrapper.get("#connection-number").setValue("90001");
    await wrapper.get("#connection-date").setValue("");
    await wrapper.get("form").trigger("submit");
    expect(wrapper.get("[role=alert]").text()).toBe("Indica la data del viaggio.");

    await wrapper.get("#connection-date").setValue("2026-12-01");
    await wrapper.get("form").trigger("submit");
    expect(wrapper.get("[role=alert]").text()).toBe("Scegli la stazione di cambio.");

    await wrapper.get("#connection-station").setValue("a");
    await wrapper.get(".station-picker > button").trigger("click");
    expect(wrapper.get(".station-picker [role=alert]").text()).toBe(
      "Scrivi almeno 2 lettere o cifre del nome.",
    );
    expect(connections).not.toHaveBeenCalled();
    expect(stationsNamed).not.toHaveBeenCalled();
  });

  it("repeats the same search, retries an unavailable one, and lets the station change", async () => {
    vi.mocked(connections).mockResolvedValueOnce({ kind: "unavailable" });
    const { wrapper } = await mountAt(ASKED);

    await wrapper.get("section > [role=alert] button").trigger("click");
    await flushPromises();
    expect(wrapper.findAll(".connection")).toHaveLength(4);

    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(connections).toHaveBeenCalledTimes(3);

    await wrapper.get(".station-picker__chosen button").trigger("click");
    expect(wrapper.find("#connection-station").exists()).toBe(true);
  });

  it("says when the chosen station is not in the catalogue", async () => {
    vi.mocked(station).mockResolvedValueOnce({ kind: "not-found" });
    vi.mocked(connections).mockResolvedValueOnce({ kind: "not-found" });

    const { wrapper } = await mountAt("/coincidenze?numero=90001&stazione=atlantide");

    expect(connections).toHaveBeenCalledWith("90001", todayInItaly(), "atlantide", 60);
    expect(wrapper.find(".station-picker__chosen").exists()).toBe(false);
    expect(wrapper.get("section > [role=alert]").text()).toBe(
      "Questa stazione non è nel catalogo di RailSpot.",
    );
  });
});
