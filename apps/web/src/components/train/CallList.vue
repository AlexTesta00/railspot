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

/** Each call with its scheduled times and what the live data say about it. */
const rows = computed(() => {
  const live = new Map((props.live?.calls ?? []).map((call) => [call.sequence, call]));
  return props.calls.map((call) => ({
    call,
    scheduled: joined([
      call.arrival === null ? null : t("calls.arrival", { time: clockTime(call.arrival) }),
      call.departure === null ? null : t("calls.departure", { time: clockTime(call.departure) }),
    ]),
    live: liveText(live.get(call.sequence)),
  }));
});

function joined(parts: readonly (string | null)[]): string {
  return parts.filter((part): part is string => part !== null).join(" · ");
}

/** What the live data say about a call, in words. */
function liveText(call: LiveCallModel | undefined): string {
  if (call?.state === "skipped") {
    return t("calls.skipped");
  }
  if (call?.state !== "expected") {
    return t("calls.noLiveData");
  }
  return joined([
    call.arrival === null ? null : t("calls.expectedArrival", { expected: expected(call.arrival) }),
    call.departure === null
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
