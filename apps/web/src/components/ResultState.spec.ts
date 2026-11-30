import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { h } from "vue";

import type { ApiResult } from "@/api/results";
import ResultState from "@/components/ResultState.vue";
import { i18n } from "@/i18n";

function mountWith(result: ApiResult<string> | null, notFoundMessage?: string) {
  return mount(ResultState<string>, {
    props: { result, ...(notFoundMessage === undefined ? {} : { notFoundMessage }) },
    slots: { default: ({ data }: { data: string }) => h("p", { class: "data" }, data) },
    global: { plugins: [i18n] },
  });
}

describe("ResultState", () => {
  it("announces a request in flight", () => {
    expect(mountWith(null).get("[role=status]").text()).toBe("Caricamento in corso…");
  });

  it("renders the data of a successful request", () => {
    const wrapper = mountWith({ kind: "ok", data: "Rimini" });

    expect(wrapper.get(".data").text()).toBe("Rimini");
    expect(wrapper.find("[role=alert]").exists()).toBe(false);
  });

  it("shows a kept answer with the time it was kept and a retry", async () => {
    const wrapper = mountWith({ kind: "ok", data: "Rimini", savedAt: "2026-11-30T08:42:00Z" });

    expect(wrapper.get("[role=status]").text()).toContain(
      "Senza rete: questo è il risultato salvato alle 09:42",
    );
    expect(wrapper.get(".data").text()).toBe("Rimini");
    await wrapper.get("button").trigger("click");

    expect(wrapper.emitted("retry")).toHaveLength(1);
  });

  it("explains a missing resource, with a message of the view when it has one", () => {
    expect(mountWith({ kind: "not-found" }).get("[role=alert]").text()).toBe(
      "Nessun risultato per questa richiesta.",
    );
    expect(mountWith({ kind: "not-found" }, "Stazione sconosciuta.").text()).toBe(
      "Stazione sconosciuta.",
    );
  });

  it("explains an invalid query without offering a retry", () => {
    const wrapper = mountWith({ kind: "invalid" });

    expect(wrapper.get("[role=alert]").text()).toContain("La richiesta non è valida");
    expect(wrapper.find("button").exists()).toBe(false);
  });

  it("asks a client that sent too many requests to wait, with a retry", async () => {
    const wrapper = mountWith({ kind: "rate-limited" });

    expect(wrapper.get("[role=alert]").text()).toContain("Troppe richieste in poco tempo");
    await wrapper.get("button").trigger("click");

    expect(wrapper.emitted("retry")).toHaveLength(1);
  });

  it("offers a retry when the service is unavailable", async () => {
    const wrapper = mountWith({ kind: "unavailable" });

    expect(wrapper.text()).toContain("Il servizio non è disponibile");
    await wrapper.get("button").trigger("click");

    expect(wrapper.emitted("retry")).toHaveLength(1);
  });
});
