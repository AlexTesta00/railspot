/**
 * Formats of the values the passenger flows show, in the active locale.
 *
 * Railway times are shown in Italian time (Europe/Rome) whatever the device's time zone: timetables
 * and stations are Italian, and a passenger compares them with station clocks. Ranges are rounded
 * outwards, so that a rounded range still contains the values it stands for.
 */
import { i18n } from "@/i18n";

/** Time zone of the railway times the flows show. */
export const RAILWAY_TIME_ZONE = "Europe/Rome";

const SECONDS_PER_MINUTE = 60;

function locale(): string {
  return i18n.global.locale.value;
}

/** Clock time of an instant in Italian time, for example `08:05`. */
export function clockTime(instant: string): string {
  return new Intl.DateTimeFormat(locale(), {
    hour: "2-digit",
    minute: "2-digit",
    timeZone: RAILWAY_TIME_ZONE,
  }).format(new Date(instant));
}

/** Date and clock time of an instant in Italian time, for example `28 nov 2026, 23:54`. */
export function dateAndTime(instant: string): string {
  return new Intl.DateTimeFormat(locale(), {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: RAILWAY_TIME_ZONE,
  }).format(new Date(instant));
}

/** A service date (`YYYY-MM-DD`, a calendar day), for example `martedì 1 dicembre 2026`. */
export function serviceDay(date: string): string {
  // A calendar day has no time zone: format it as the UTC midnight it is parsed to.
  return new Intl.DateTimeFormat(locale(), {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${date}T00:00:00Z`));
}

/** Today's date in Italy, `YYYY-MM-DD`: the default service date of a search. */
export function todayInItaly(now: Date = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: RAILWAY_TIME_ZONE,
  }).formatToParts(now);
  const fields = new Map(parts.map(({ type, value }) => [type, value]));
  return (["year", "month", "day"] as const).map((type) => fields.get(type)).join("-");
}

/** A whole number with the locale's grouping, for example `1.234`. */
export function wholeNumber(value: number): string {
  return new Intl.NumberFormat(locale(), { maximumFractionDigits: 0 }).format(value);
}

/** Items joined as Italian lists them, for example `3 e 4` or `3, 4 e 5`. */
export function listed(items: readonly string[]): string {
  return new Intl.ListFormat(locale(), { style: "long", type: "conjunction" }).format(items);
}

/** A range in whole units, rounded outwards. */
export interface WholeRange {
  readonly from: number;
  readonly to: number;
}

/** `value`, with a negative zero made positive so that it never shows as `-0`. */
function unsigned(value: number): number {
  return value === 0 ? 0 : value;
}

/** A range of seconds as whole minutes, rounded outwards. */
export function minutesRange(lowerSeconds: number, upperSeconds: number): WholeRange {
  return {
    from: unsigned(Math.floor(lowerSeconds / SECONDS_PER_MINUTE)),
    to: unsigned(Math.ceil(upperSeconds / SECONDS_PER_MINUTE)),
  };
}

/** A range of metres as whole metres, rounded outwards. */
export function metresRange(startMetres: number, endMetres: number): WholeRange {
  return { from: unsigned(Math.floor(startMetres)), to: unsigned(Math.ceil(endMetres)) };
}

/** A delay in seconds as whole minutes, to the nearest minute. */
export function delayMinutes(delaySeconds: number): number {
  return unsigned(Math.round(delaySeconds / SECONDS_PER_MINUTE));
}

/** Whole minutes of an age in seconds, rounded down: "2 minutes ago" until the third begins. */
export function ageMinutes(ageSeconds: number): number {
  return Math.floor(Math.max(ageSeconds, 0) / SECONDS_PER_MINUTE);
}

/** A whole number with its sign, for example `+5` or `-3`. */
export function signed(value: number): string {
  return new Intl.NumberFormat(locale(), {
    maximumFractionDigits: 0,
    signDisplay: "exceptZero",
  }).format(value);
}

const KMH_PER_M_S = 3.6;

/** A range of speeds in metres per second as kilometres per hour, to a tenth, rounded outwards. */
export function kilometresPerHourRange(
  slowMetresPerSecond: number,
  fastMetresPerSecond: number,
): {
  readonly from: string;
  readonly to: string;
} {
  const tenth = new Intl.NumberFormat(locale(), {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });
  return {
    from: tenth.format(Math.floor(slowMetresPerSecond * KMH_PER_M_S * 10) / 10),
    to: tenth.format(Math.ceil(fastMetresPerSecond * KMH_PER_M_S * 10) / 10),
  };
}
