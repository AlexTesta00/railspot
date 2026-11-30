import type { WalkStepModel } from "@railspot/api-client";
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import WalkRoute from "@/components/station/WalkRoute.vue";
import { i18n } from "@/i18n";

function step(change: Partial<WalkStepModel>): WalkStepModel {
  return { kind: "walk", length_m: 40, incline: null, passage: null, tracks: [], ...change };
}

function steps(...list: WalkStepModel[]) {
  const wrapper = mount(WalkRoute, {
    props: { steps: list, from: "3", to: "10" },
    global: { plugins: [i18n] },
  });
  return wrapper.findAll("li").map((item) => item.text());
}

describe("WalkRoute", () => {
  it("words each step, then the arrival", () => {
    expect(
      steps(
        step({ kind: "stairs", length_m: 8, incline: "down" }),
        step({ length_m: 120.4, passage: "underpass" }),
        step({ kind: "escalator", length_m: 11, incline: "up" }),
        step({ kind: "lift", length_m: 0 }),
        step({ length_m: 32, tracks: ["10"] }),
      ),
    ).toEqual([
      "Scendi le scale",
      "Cammina per 120 m nel sottopassaggio",
      "Sali con la scala mobile",
      "Prendi l'ascensore",
      "Cammina per 32 m lungo il marciapiede del binario 10",
      "Sei al binario 10.",
    ]);
  });

  it("says no direction when the map gives none, and names every track of a platform", () => {
    expect(
      steps(
        step({ kind: "stairs" }),
        step({ kind: "escalator", incline: "down" }),
        step({ kind: "escalator" }),
        step({ kind: "stairs", incline: "up" }),
        step({ passage: "overpass" }),
        step({ length_m: 15 }),
        step({ tracks: ["3", "4"] }),
      ),
    ).toEqual([
      "Prendi le scale",
      "Scendi con la scala mobile",
      "Prendi la scala mobile",
      "Sali le scale",
      "Cammina per 40 m sul sovrappasso",
      "Cammina per 15 m",
      "Cammina per 40 m lungo il marciapiede dei binari 3 e 4",
      "Sei al binario 10.",
    ]);
  });

  it("says where the walk starts", () => {
    const wrapper = mount(WalkRoute, {
      props: { steps: [step({})], from: "3", to: "10" },
      global: { plugins: [i18n] },
    });

    expect(wrapper.get("h3").text()).toBe("Passo per passo");
    expect(wrapper.get(".hint").text()).toContain(
      "marciapiede del binario 3 più vicino al primo passo",
    );
    expect(wrapper.get("ol").attributes("role")).toBe("list");
  });
});
