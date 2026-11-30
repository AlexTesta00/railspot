<script setup lang="ts">
import type { CallModel, LiveCallModel, LiveEventModel, LiveRunModel } from "@railspot/api-client";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

import { clockTime, delayMinutes, signed } from "@/format";

const props = defineProps<{
  calls: readonly CallModel[];
  /** What the live data say about the run, if anything. */
  live: LiveRunModel | null;
}>();

const { t } = useI18n();

/**
 * Each call with its scheduled times and what the live data say about it.
 *
 * As in printed timetables, the first stop shows only its departure and the last one only its
 * arrival when they have one: timetables state both at the terminals, with the same time.
 */
const rows = computed(() => {
  const live = new Map((props.live?.calls ?? []).map((call) => [call.sequence, call]));
  const last = props.calls.length - 1;
  return props.calls.map((call, index) => {
    const omitted = {
      arrival: index === 0 && call.departure !== null,
      departure: index === last && call.arrival !== null,
    };
    return {
      call,
      scheduled: joined([
        call.arrival === null || omitted.arrival
          ? null
          : t("calls.arrival", { time: clockTime(call.arrival) }),
        call.departure === null || omitted.departure
          ? null
          : t("calls.departure", { time: clockTime(call.departure) }),
      ]),
      live: liveText(live.get(call.sequence), omitted),
    };
  });
});

function joined(parts: readonly (string | null)[]): string {
  return parts.filter((part): part is string => part !== null).join(" · ");
}

/** What the live data say about a call, in words, leaving out the events a terminal omits. */
function liveText(
  call: LiveCallModel | undefined,
  omitted: { readonly arrival: boolean; readonly departure: boolean },
): string {
  if (call?.state === "skipped") {
    return t("calls.skipped");
  }
  if (call?.state !== "expected") {
    return t("calls.noLiveData");
  }
  return joined([
    call.arrival === null || omitted.arrival
      ? null
      : t("calls.expectedArrival", { expected: expected(call.arrival) }),
    call.departure === null || omitted.departure
      ? null
      : t("calls.expectedDeparture", { expected: expected(call.departure) }),
  ]);
}

/** "08:15 (+5 min)": the expected time and its delay. */
function expected(event: LiveEventModel): string {
  const minutes = delayMinutes(event.delay_s);
  const delay = minutes === 0 ? t("calls.noDelay") : t("calls.delay", { minutes: signed(minutes) });
  return `${clockTime(event.expected)} (${delay})`;
}
</script>

<template>
  <ol class="call-list">
    <li v-for="row in rows" :key="row.call.sequence">
      <span class="call-stop">{{ row.call.stop.name }}</span>
      <span class="call-times">{{ row.scheduled }}</span>
      <span v-if="row.call.platform.value" class="call-platform">
        {{ t("calls.platform", { platform: row.call.platform.value }) }}
      </span>
      <span
        v-if="live !== null && !live.cancelled"
        class="call-live"
        :class="{ 'call-live--stale': live.freshness !== 'fresh' }"
        >{{ row.live }}</span
      >
    </li>
  </ol>
</template>
