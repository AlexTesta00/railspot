import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { trainRuns } from "@/api/railspot";
import { todayInItaly } from "@/format";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";
import { liveWith, runList, syntheticRun } from "@/testing/fixtures";
import TrainSearchView from "@/views/TrainSearchView.vue";

vi.mock("@/api/railspot", () => ({ trainRuns: vi.fn() }));

const ASKED = "/treni?numero=90001&data=2026-12-01";

async function mountAt(path: string) {
  const router = createAppRouter(createMemoryHistory());
  await router.push(path);
  const wrapper = mount(TrainSearchView, { global: { plugins: [i18n, router] } });
  await flushPromises();
  return { wrapper, router };
}

function lines(wrapper: Awaited<ReturnType<typeof mountAt>>["wrapper"], selector: string) {
  return wrapper.findAll(selector).map((node) => node.text().replace(/\s+/g, " "));
}

describe("TrainSearchView", () => {
  beforeEach(() => {
    vi.mocked(trainRuns).mockResolvedValue({ kind: "ok", data: runList([syntheticRun()]) });
  });

  it("asks for a number, with today's date in Italy by default", async () => {
    const { wrapper } = await mountAt("/treni");

    expect(wrapper.get("h1").text()).toBe("Cerca un treno");
    expect(wrapper.get<HTMLInputElement>("#train-date").element.value).toBe(todayInItaly());
    expect(trainRuns).not.toHaveBeenCalled();
  });

  it("shows each stop with its scheduled times in Italian time and its live state", async () => {
    const { wrapper } = await mountAt(ASKED);

    expect(trainRuns).toHaveBeenCalledWith("90001", "2026-12-01");
    expect(wrapper.get("[role=status]").text()).toBe("Un treno trovato.");
    expect(wrapper.get("h2").text()).toBe("Treno 90001");
    expect(wrapper.get(".train-run__route").text().replace(/\s+/g, " ")).toBe(
      "Synthetic Rail · S99 · per Delta",
    );
    expect(lines(wrapper, ".call-times")).toEqual([
      "partenza 08:00",
      "arrivo 08:20 · partenza 08:21",
      "arrivo 08:40 · partenza 08:41",
      "arrivo 09:00",
    ]);
    expect(lines(wrapper, ".call-live")).toEqual([
      "partenza prevista 08:05 (+5 min)",
      "arrivo previsto 08:25 (+5 min) · partenza prevista 08:21 (senza ritardo)",
      "non ferma, secondo i dati in tempo reale",
      "nessun dato in tempo reale per questa fermata",
    ]);
    expect(wrapper.get(".live-status").text()).toContain(
      "Dati in tempo reale aggiornati un minuto fa.",
    );
    expect(wrapper.text()).toContain("Fonte: synthetic-live · pubblicato dalla fonte");
    expect(wrapper.text()).toContain("Fonte: synthetic-timetable · programmato");
    expect(wrapper.text()).toContain("Binari: non comunicati da nessuna fonte autorizzata.");
    expect(wrapper.text()).toContain("Synthetic timetable credit");
  });

  it("marks stale live data as a reference only", async () => {
    const stale = liveWith({ freshness: "stale", age_s: 330 });
    vi.mocked(trainRuns).mockResolvedValueOnce({
      kind: "ok",
      data: runList([syntheticRun(stale)]),
    });

    const { wrapper } = await mountAt(ASKED);

    expect(wrapper.get(".live-status strong").text()).toBe(
      "Dati in tempo reale non aggiornati da 5 minuti: solo come riferimento, non descrivono la situazione attuale.",
    );
    expect(wrapper.findAll(".call-live--stale")).toHaveLength(4);
  });

  it("says when the live data cancel the run, or why there are none", async () => {
    const cancelled = liveWith({ cancelled: true, calls: [] });
    const none = { value: null, unknown_reason: "No live source is configured." };
    vi.mocked(trainRuns).mockResolvedValueOnce({
      kind: "ok",
      data: runList([syntheticRun(cancelled), syntheticRun(none)]),
    });

    const { wrapper } = await mountAt(ASKED);

    const [first, second] = wrapper.findAll("article");
    expect(wrapper.get("[role=status]").text()).toBe(
      "2 treni trovati con questo numero: scegli il tuo dal percorso.",
    );
    expect(first?.text()).toContain("Treno soppresso, secondo i dati in tempo reale.");
    expect(first?.find(".call-live").exists()).toBe(false);
    expect(second?.text()).toContain("Nessun dato in tempo reale: sono mostrati gli orari");
    expect(second?.get(".live-status [lang=en]").text()).toBe("No live source is configured.");
  });

  it("keeps a date the timetables do not cover apart from a train that does not run", async () => {
    vi.mocked(trainRuns).mockResolvedValueOnce({ kind: "ok", data: runList([], false) });
    const uncovered = await mountAt(ASKED);
    expect(uncovered.wrapper.get("[role=status]").text()).toBe(
      "Gli orari importati non coprono martedì 1 dicembre 2026: RailSpot non può dire se il treno circola.",
    );

    vi.mocked(trainRuns).mockResolvedValueOnce({ kind: "ok", data: runList([]) });
    const { wrapper } = await mountAt(ASKED);
    expect(wrapper.get("[role=status]").text()).toBe(
      "Nessun treno 90001 circola martedì 1 dicembre 2026 secondo gli orari importati.",
    );
  });

  it("checks the number and the date before searching", async () => {
    const { wrapper } = await mountAt("/treni");

    await wrapper.get("#train-number").setValue("FR 9999");
    await wrapper.get("form").trigger("submit");
    expect(wrapper.get("[role=alert]").text()).toBe(
      "Il numero del treno può contenere solo lettere e cifre, fino a 10.",
    );

    await wrapper.get("#train-number").setValue("2612");
    await wrapper.get("#train-date").setValue("");
    await wrapper.get("form").trigger("submit");
    expect(wrapper.get("[role=alert]").text()).toBe("Indica la data del viaggio.");
    expect(trainRuns).not.toHaveBeenCalled();
  });

  it("puts a new search in the address and repeats the same one on demand", async () => {
    const { wrapper, router } = await mountAt("/treni");

    await wrapper.get("#train-number").setValue(" 90001 ");
    await wrapper.get("#train-date").setValue("2026-12-01");
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(router.currentRoute.value.query).toEqual({ numero: "90001", data: "2026-12-01" });

    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(trainRuns).toHaveBeenCalledTimes(2);
  });

  it("lets an unavailable search be retried", async () => {
    vi.mocked(trainRuns).mockResolvedValueOnce({ kind: "unavailable" });
    const { wrapper } = await mountAt("/treni?numero=90001");

    expect(trainRuns).toHaveBeenCalledWith("90001", todayInItaly());
    await wrapper.get("[role=alert] button").trigger("click");
    await flushPromises();

    expect(wrapper.get("h2").text()).toBe("Treno 90001");
  });

  it("shows a known platform, and a run without line or destination", async () => {
    const base = syntheticRun();
    const run = {
      ...base,
      route: null,
      headsign: null,
      calls: base.calls.map((call) => ({
        ...call,
        platform: { value: "3", provenance: base.provenance },
      })),
    };
    vi.mocked(trainRuns).mockResolvedValueOnce({ kind: "ok", data: runList([run]) });

    const { wrapper } = await mountAt(ASKED);

    expect(wrapper.get(".train-run__route").text()).toBe("Synthetic Rail");
    expect(wrapper.findAll(".call-platform")[0]?.text()).toBe("binario 3");
    expect(wrapper.text()).not.toContain("Binari: non comunicati");
  });

  it("shows only the departure of the first stop and the arrival of the last one", async () => {
    const base = syntheticRun();
    const last = base.calls.length - 1;
    const calls = base.calls.map((call, index) => {
      if (index === 0) {
        return { ...call, arrival: call.departure };
      }
      return index === last ? { ...call, departure: call.arrival } : call;
    });
    vi.mocked(trainRuns).mockResolvedValueOnce({
      kind: "ok",
      data: runList([{ ...base, calls }]),
    });

    const { wrapper } = await mountAt(ASKED);

    const times = wrapper.findAll(".call-times").map((node) => node.text());
    expect(times[0]).toBe("partenza 08:00");
    expect(times.at(-1)).toBe("arrivo 09:00");
  });
});
