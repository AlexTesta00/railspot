import type {
  ArrivalConnectionsModel,
  CallModel,
  ConnectionList,
  ConnectionModel,
  ProvenanceModel,
} from "@railspot/api-client";
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { connections, station, stationsNamed } from "@/api/railspot";
import { todayInItaly } from "@/format";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";
import { FRESH_LIVE, STATION, syntheticRun, TIMETABLE_CREDIT } from "@/testing/fixtures";
import ConnectionsView from "@/views/ConnectionsView.vue";

vi.mock("@/api/railspot", () => ({
  connections: vi.fn(),
  station: vi.fn(),
  stationsNamed: vi.fn(),
}));

/* Synthetic answers: trains, times and walks are made up for the tests. */
const ENGINE: ProvenanceModel = {
  source: "railspot-geometric-engine",
  retrieved_at: "2026-12-01T07:01:00Z",
  status: "inferred",
};
const RUN = syntheticRun();
const SUMMARY = {
  operator: RUN.operator,
  numbers: RUN.numbers,
  service_date: RUN.service_date,
  mode: RUN.mode,
  route: RUN.route,
  headsign: RUN.headsign,
  provenance: RUN.provenance,
};
const NO_LIVE = { value: null, unknown_reason: "No live source is configured." };

function stopCall(changes: Partial<CallModel>): CallModel {
  return {
    sequence: 1,
    stop: { id: "S2", name: "Alfa Centrale", location: null },
    arrival: null,
    departure: null,
    platform: { value: null, unknown_reason: "Platform assignment is not covered." },
    ...changes,
  };
}

function departure(
  number: string,
  time: string,
  changes: Partial<ConnectionModel> = {},
): ConnectionModel {
  return {
    run: { ...SUMMARY, numbers: [number], headsign: "Beta" },
    call: stopCall({ departure: time }),
    scheduled_window_s: 240,
    live: NO_LIVE,
    departure: { instant: time, basis: "scheduled" },
    window_s: 240,
    assessment: {
      value: {
        distance: { start_m: 0, end_m: 600.4 },
        walking_time: { lower_s: 0, upper_s: 656.6 },
        margin: { lower_s: -416.6, upper_s: 240 },
        state: "depends",
        platform_pairs: 4,
        unconnected_pairs: 0,
      },
      provenance: ENGINE,
    },
    ...changes,
  };
}

function arrival(changes: Partial<ArrivalConnectionsModel> = {}): ArrivalConnectionsModel {
  return {
    run: SUMMARY,
    call: stopCall({ sequence: 2, arrival: "2026-12-01T07:20:00Z" }),
    live: NO_LIVE,
    arrival: { instant: "2026-12-01T07:20:00Z", basis: "scheduled" },
    connections: [],
    ...changes,
  };
}

function answer(arrivals: ArrivalConnectionsModel[]): ConnectionList {
  return {
    number: "90001",
    service_date: "2026-12-01",
    station_id: "alfa",
    window_minutes: 60,
    notice: "On schedule only: synthetic notice.",
    walking_speeds: {
      value: { slow_m_s: 0.9144, fast_m_s: 1.2192 },
      provenance: {
        source: "fhwa-mutcd",
        retrieved_at: "2026-11-29T20:35:00Z",
        status: "observed",
      },
    },
    arrivals,
    timetables: [],
    attributions: [TIMETABLE_CREDIT],
  };
}

const LIVE_ARRIVAL = arrival({
  live: { ...FRESH_LIVE, value: { freshness: "fresh", age_s: 60, cancelled: false, call: null } },
  arrival: { instant: "2026-12-01T07:45:00Z", basis: "live" },
  connections: [
    departure("90003", "2026-12-01T07:24:00Z", {
      departure: { instant: "2026-12-01T07:31:00Z", basis: "live" },
      window_s: -840,
      assessment: {
        value: {
          distance: { start_m: 0, end_m: 600.4 },
          walking_time: { lower_s: 0, upper_s: 656.6 },
          margin: { lower_s: -1496.6, upper_s: -840 },
          state: "too-short",
          platform_pairs: 4,
          unconnected_pairs: 0,
        },
        provenance: ENGINE,
      },
    }),
    departure("90009", "2026-12-01T07:20:30Z", {
      live: {
        ...FRESH_LIVE,
        value: { freshness: "fresh", age_s: 60, cancelled: true, call: null },
      },
      departure: { instant: null, basis: "live" },
      scheduled_window_s: 30,
      window_s: null,
      assessment: { value: null, unknown_reason: "No connection: the live data cancel this run." },
    }),
    departure("90005", "2026-12-01T07:50:00Z", { scheduled_window_s: 1800, window_s: 300 }),
    departure("90007", "2026-12-01T08:40:00Z", {
      scheduled_window_s: 4800,
      window_s: 3300,
      assessment: {
        value: {
          distance: { start_m: 0, end_m: 600.4 },
          walking_time: { lower_s: 0, upper_s: 656.6 },
          margin: { lower_s: 2643.4, upper_s: 3300 },
          state: "fits",
          platform_pairs: 4,
          unconnected_pairs: 2,
        },
        provenance: ENGINE,
      },
    }),
  ],
});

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
    vi.mocked(connections).mockResolvedValue({ kind: "ok", data: answer([LIVE_ARRIVAL]) });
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
      "Treno 90003 per Beta",
      "Treno 90009 per Beta",
      "Treno 90005 per Beta",
      "Treno 90007 per Beta",
    ]);
    const [late, cancelled, mixed, reached] = wrapper.findAll(".connection");
    expect(late?.text()).toContain(
      "Partenza programmata alle 08:24, prevista alle 08:31 secondo i dati in tempo reale",
    );
    expect(late?.text()).toContain(
      "Tempo per il cambio: -14 min con gli orari previsti (4 min secondo l'orario)",
    );
    expect(late?.get(".connection__state").text()).toBe(
      "Troppo stretta: non basta nemmeno tra i binari più vicini al passo più veloce.",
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
    expect(mixed?.text()).toContain("Dipende dai binari e dal passo");
    expect(reached?.get(".connection__state").text()).toContain("Non è una garanzia.");
    expect(reached?.text()).toContain(
      "Per 2 coppie di binari la mappa non mostra un percorso a piedi.",
    );
    expect(wrapper.text()).toContain("Passo ipotizzato: da 3,2 a 4,4 km/h");
    expect(wrapper.text()).toContain("Fonte: fhwa-mutcd");
    expect(wrapper.text()).toContain("Synthetic timetable credit");
  });

  it("says when an arrival is ruled out, has no departure, or keeps its schedule", async () => {
    vi.mocked(connections).mockResolvedValueOnce({
      kind: "ok",
      data: answer([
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
    vi.mocked(connections).mockResolvedValueOnce({ kind: "ok", data: answer([arrival()]) });
    const onSchedule = await mountAt(ASKED);
    expect(onSchedule.wrapper.get(".notice").text()).toContain("Solo sugli orari programmati");

    vi.mocked(connections).mockResolvedValueOnce({ kind: "ok", data: answer([]) });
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
