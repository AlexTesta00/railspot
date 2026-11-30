import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import AttributionList from "@/components/AttributionList.vue";
import ProvenanceNote from "@/components/ProvenanceNote.vue";
import UnknownValue from "@/components/UnknownValue.vue";
import { i18n } from "@/i18n";

const global = { plugins: [i18n] };

describe("UnknownValue", () => {
  it("says what is unknown and keeps the API's reason as an English technical detail", () => {
    const wrapper = mount(UnknownValue, {
      props: { message: "Binario non disponibile.", reason: "Platform assignment is not covered." },
      global,
    });

    expect(wrapper.get("p").text()).toBe("Binario non disponibile.");
    expect(wrapper.get("summary").text()).toBe("Dettaglio tecnico (in inglese)");
    expect(wrapper.get("[lang=en]").text()).toBe("Platform assignment is not covered.");
  });

  it("shows no detail without a reason", () => {
    const wrapper = mount(UnknownValue, { props: { message: "Nessun dato." }, global });

    expect(wrapper.find("details").exists()).toBe(false);
  });
});

describe("ProvenanceNote", () => {
  it("names the source, its status and when the source measured the value", () => {
    const wrapper = mount(ProvenanceNote, {
      props: {
        provenance: {
          source: "synthetic-live",
          retrieved_at: "2026-12-01T07:30:00Z",
          observed_at: "2026-12-01T07:29:30Z",
          status: "observed",
        },
      },
      global,
    });

    expect(wrapper.text()).toBe(
      "Fonte: synthetic-live · pubblicato dalla fonte · rilevato il 1 dic 2026, 08:29",
    );
  });

  it("otherwise says when RailSpot obtained it", () => {
    const wrapper = mount(ProvenanceNote, {
      props: {
        provenance: {
          source: "trenord-gtfs",
          retrieved_at: "2026-11-28T22:54:00Z",
          status: "scheduled",
        },
      },
      global,
    });

    expect(wrapper.text()).toBe(
      "Fonte: trenord-gtfs · programmato · ottenuto il 28 nov 2026, 23:54",
    );
  });
});

describe("AttributionList", () => {
  it("lists every credit the sources require, with a link to the licence when known", () => {
    const wrapper = mount(AttributionList, {
      props: {
        attributions: [
          {
            source: "openstreetmap",
            text: "© OpenStreetMap contributors",
            licence: "ODbL 1.0",
            licence_url: "https://opendatacommons.org/licenses/odbl/1-0/",
          },
          { source: "local", text: "Local data", licence: "CC0", licence_url: null },
        ],
      },
      global,
    });

    const items = wrapper.findAll("li");
    const text = (index: number) => items[index]?.text().replace(/\s+/g, " ");
    expect(wrapper.get("aside").attributes("aria-label")).toBe("Fonti e licenze");
    expect(text(0)).toBe("© OpenStreetMap contributors (ODbL 1.0)");
    expect(items[0]?.get("a").attributes("href")).toBe(
      "https://opendatacommons.org/licenses/odbl/1-0/",
    );
    expect(text(1)).toBe("Local data (CC0)");
  });

  it("renders nothing without attributions", () => {
    expect(mount(AttributionList, { props: { attributions: [] }, global }).html()).toBe(
      "<!--v-if-->",
    );
  });
});
