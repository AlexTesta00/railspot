import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";

import { report } from "@/api/observations";
import ReportForm from "@/components/station/ReportForm.vue";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";

vi.mock("@/api/observations", () => ({ report: vi.fn() }));

const KEPT = {
  kind: "kept" as const,
  data: {
    id: "7f3c8e0a-0000-4000-8000-000000000000",
    kind: "platform" as const,
    station_id: "alfa",
    train_number: "90001",
    service_date: "2026-12-01",
    track: "3",
    received_at: "2026-12-01T09:30:00Z",
    kept_until: "2027-12-01T09:30:00Z",
  },
};

function mountForm() {
  return mount(ReportForm, {
    props: { stationId: "alfa", tracks: ["1 Est", "3"] },
    global: { plugins: [i18n, createAppRouter(createMemoryHistory())] },
  });
}

async function fill(
  wrapper: ReturnType<typeof mountForm>,
  values: { number?: string; seen?: string; track?: string; sector?: string; coach?: string },
  confirm = true,
) {
  await wrapper.get("#report-number").setValue(values.number ?? "90001");
  await wrapper.get(`#report-seen-${values.seen ?? "platform"}`).setValue(true);
  await wrapper.get("#report-track").setValue(values.track ?? " 1   Est ");
  if (values.sector !== undefined) {
    await wrapper.get("#report-sector").setValue(values.sector);
  }
  if (values.coach !== undefined) {
    await wrapper.get("#report-coach").setValue(values.coach);
  }
  await wrapper.get("#report-confirmed").setValue(confirm);
  await wrapper.get("form").trigger("submit");
  await flushPromises();
}

describe("ReportForm", () => {
  beforeEach(() => {
    vi.mocked(report).mockResolvedValue(KEPT);
  });

  it("shows the notice next to the confirmation and suggests the known tracks", () => {
    const wrapper = mountForm();

    expect(wrapper.get("#report-notice").text()).toContain("Segnalazione anonima.");
    expect(wrapper.get("#report-notice").text()).toContain("cancellata dopo 12 mesi");
    expect(wrapper.get("#report-confirmed").attributes("aria-describedby")).toBe("report-notice");
    const options = wrapper.findAll("datalist option").map((option) => option.attributes("value"));
    expect(options).toEqual(["1 Est", "3"]);
    expect(wrapper.find("#report-sector").exists()).toBe(false);
  });

  it("sends the platform of a train, and says until when the report is kept", async () => {
    const wrapper = mountForm();

    await fill(wrapper, {});

    expect(report).toHaveBeenCalledWith({
      station_id: "alfa",
      train_number: "90001",
      track: "1 Est",
      kind: "platform",
    });
    expect(wrapper.get("[role=status]").text()).toBe(
      "Grazie: segnalazione registrata in forma anonima. Sarà cancellata il mercoledì 1 dicembre 2027.",
    );
    expect(wrapper.get<HTMLInputElement>("#report-confirmed").element.checked).toBe(false);
  });

  it("sends where the front or a numbered coach stopped", async () => {
    const wrapper = mountForm();

    await fill(wrapper, { seen: "front", sector: "c" });
    await fill(wrapper, { seen: "coach", sector: "D", coach: "7" });

    expect(vi.mocked(report).mock.calls.map(([input]) => input)).toEqual([
      {
        station_id: "alfa",
        train_number: "90001",
        track: "1 Est",
        kind: "coach-position",
        part: "front",
        sector: "c",
      },
      {
        station_id: "alfa",
        train_number: "90001",
        track: "1 Est",
        kind: "coach-position",
        part: "coach",
        coach: 7,
        sector: "D",
      },
    ]);
  });

  it.each([
    [{ number: "9 0" }, true, "Il numero del treno può contenere solo lettere e cifre"],
    [{ track: "!" }, true, "Scrivi il binario come sui cartelli"],
    [{}, false, "conferma di aver letto l'informativa"],
    [{ seen: "front", sector: "7" }, true, "Scrivi la lettera del settore"],
    [{ seen: "coach", sector: "C", coach: "0" }, true, "Scrivi il numero della carrozza"],
  ])("checks %o (confirmed: %s) before sending", async (values, confirm, message) => {
    const wrapper = mountForm();

    await fill(wrapper, values, confirm);

    expect(wrapper.get("[role=alert]").text()).toContain(message);
    expect(report).not.toHaveBeenCalled();
  });

  it.each([
    [
      { kind: "refused", reason: "no-run-due" },
      "Nessun treno 90001 è atteso ora in questa stazione",
    ],
    [{ kind: "refused", reason: "ambiguous-run" }, "Più treni con il numero 90001"],
    [{ kind: "refused", reason: "outdated-notice" }, "L'informativa è cambiata"],
    [{ kind: "refused", reason: "too-many-reports" }, "Hai inviato molte segnalazioni"],
    [{ kind: "refused", reason: "too-many-requests" }, "Troppe richieste in poco tempo"],
    [{ kind: "refused", reason: "invalid" }, "La segnalazione non è valida"],
    [{ kind: "not-found" }, "Questa stazione non è nel catalogo di RailSpot."],
    [{ kind: "unavailable" }, "Il servizio non è disponibile"],
  ] as const)("explains the outcome %o", async (outcome, message) => {
    vi.mocked(report).mockResolvedValueOnce(outcome);
    const wrapper = mountForm();

    await fill(wrapper, {});

    expect(wrapper.get("[role=alert]").text()).toContain(message);
  });

  it("leads from the notice to the privacy page", () => {
    const link = mountForm().get("a[href='/privacy']");

    expect(link.text()).toBe("Come RailSpot tratta i dati");
  });
});
