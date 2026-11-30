import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import StateBadge from "@/components/StateBadge.vue";
import { i18n } from "@/i18n";

describe("StateBadge", () => {
  it.each([
    ["fits", "Ci sta."],
    ["depends", "Dipende."],
    ["too-short", "Troppo stretta."],
  ] as const)("names the state %s in words, with a hidden icon", (state, text) => {
    const wrapper = mount(StateBadge, { props: { state }, global: { plugins: [i18n] } });

    expect(wrapper.text()).toBe(text);
    expect(wrapper.classes()).toContain(`state-badge--${state}`);
    expect(wrapper.get("svg").attributes("aria-hidden")).toBe("true");
  });
});
