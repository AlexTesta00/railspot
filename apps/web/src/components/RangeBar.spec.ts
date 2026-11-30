import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import RangeBar from "@/components/RangeBar.vue";

function bar(lower: number, upper: number) {
  return mount(RangeBar, { props: { lower, upper } });
}

describe("RangeBar", () => {
  it("spans the range and zero, and marks zero", () => {
    const wrapper = bar(-300, 780);

    expect(wrapper.attributes("aria-hidden")).toBe("true");
    expect(wrapper.get(".range__span").attributes("style")).toBe("left: 0%; right: 0%;");
    expect(wrapper.get(".range__zero").attributes("style")).toBe("left: 27.8%;");
  });

  it("starts at zero when the whole range is above it", () => {
    const wrapper = bar(536, 1620);

    expect(wrapper.get(".range__span").attributes("style")).toBe("left: 33.1%; right: 0%;");
    expect(wrapper.get(".range__zero").attributes("style")).toBe("left: 0%;");
  });

  it("ends at zero when the whole range is below it", () => {
    const wrapper = bar(-600, -60);

    expect(wrapper.get(".range__span").attributes("style")).toBe("left: 0%; right: 10%;");
    expect(wrapper.get(".range__zero").attributes("style")).toBe("left: 100%;");
  });

  it("draws nothing for an empty range at zero", () => {
    expect(bar(0, 0).find(".range").exists()).toBe(false);
  });
});
