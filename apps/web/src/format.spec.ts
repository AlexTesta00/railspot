import { describe, expect, it } from "vitest";

import {
  clockTime,
  dateAndTime,
  delayMinutes,
  listed,
  metresRange,
  minutesRange,
  serviceDay,
  todayInItaly,
  wholeNumber,
} from "@/format";

describe("formats", () => {
  it("show railway times in Italian time", () => {
    expect(clockTime("2026-12-01T22:50:00Z")).toBe("23:50");
    expect(clockTime("2026-07-01T22:50:00Z"), "summer time is UTC+2").toBe("00:50");
    expect(dateAndTime("2026-11-28T22:54:00Z")).toBe("28 nov 2026, 23:54");
  });

  it("show service dates as calendar days", () => {
    expect(serviceDay("2026-12-01")).toBe("martedì 1 dicembre 2026");
  });

  it("take today's date in Italy, not in the device's time zone", () => {
    expect(todayInItaly(new Date("2026-11-30T23:30:00Z"))).toBe("2026-12-01");
    expect(todayInItaly(new Date("2026-11-30T22:30:00Z"))).toBe("2026-11-30");
  });

  it("round ranges outwards so that they still contain their values", () => {
    expect(minutesRange(60.4, 858)).toEqual({ from: 1, to: 15 });
    expect(minutesRange(-840, -1)).toEqual({ from: -14, to: 0 });
    expect(Object.is(minutesRange(-840, -1).to, -0)).toBe(false);
    expect(metresRange(48.9, 767.8)).toEqual({ from: 48, to: 768 });
  });

  it("show whole numbers and delays in minutes", () => {
    expect(wholeNumber(12_345.4)).toBe("12.345");
    expect(delayMinutes(300)).toBe(5);
    expect(delayMinutes(-20)).toBe(0);
    expect(Object.is(delayMinutes(-20), -0)).toBe(false);
  });
});

describe("listed", () => {
  it("joins items as Italian lists them", () => {
    expect(listed(["3"])).toBe("3");
    expect(listed(["3", "4"])).toBe("3 e 4");
    expect(listed(["3", "4", "5"])).toBe("3, 4 e 5");
  });
});
