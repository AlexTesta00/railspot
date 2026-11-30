<script setup lang="ts">
import type { ConnectionModel } from "@railspot/api-client";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

import ProvenanceNote from "@/components/ProvenanceNote.vue";
import RangeBar from "@/components/RangeBar.vue";
import StateBadge from "@/components/StateBadge.vue";
import UnknownValue from "@/components/UnknownValue.vue";
import { clockTime, metresRange, minutesRange } from "@/format";

const props = defineProps<{ connection: ConnectionModel }>();

const { t } = useI18n();

const train = computed(() =>
  t("trains.run", { numbers: props.connection.run.numbers.join(" / ") }),
);

/** The line and the destination, as far as the timetable gives them. */
const line = computed(() => {
  const { route, headsign } = props.connection.run;
  return [route, headsign === null ? null : t("trains.towards", { headsign })]
    .filter((part) => part !== null)
    .join(" · ");
});

/** The departure: scheduled, and expected when fresh live data give it. */
const departure = computed(() => {
  const { call, departure: used } = props.connection;
  const scheduled = call.departure === null ? "" : clockTime(call.departure);
  if (used.basis === "live" && used.instant !== null) {
    return t("connections.departureExpected", { scheduled, expected: clockTime(used.instant) });
  }
  return t("connections.departureScheduled", { scheduled });
});

/** Why there is no connection when the live data rule the departure out. */
const ruledOut = computed(() => {
  const { departure: used, live } = props.connection;
  if (used.instant !== null) {
    return null;
  }
  return live.value?.cancelled === true ? t("connections.cancelled") : t("connections.skipped");
});

const window = computed(() => {
  const { window_s: used, scheduled_window_s: scheduled } = props.connection;
  const minutes = (seconds: number) => Math.round(seconds / 60);
  if (used === null || used === scheduled) {
    return t("connections.window", { minutes: minutes(scheduled) });
  }
  return t("connections.windowChanged", {
    minutes: minutes(used),
    scheduled: minutes(scheduled),
  });
});
</script>

<template>
  <li
    class="connection"
    :class="connection.assessment.value ? `connection--${connection.assessment.value.state}` : null"
  >
    <p class="connection__train">
      <strong>{{ train }}</strong>
      <template v-if="line !== ''"> · {{ line }}</template>
    </p>
    <p>{{ departure }}</p>
    <p v-if="ruledOut !== null">
      <strong>{{ ruledOut }}</strong>
    </p>
    <template v-else>
      <p>{{ window }}</p>
      <UnknownValue
        v-if="connection.assessment.value === null"
        :message="t('connections.notAssessed')"
        :reason="connection.assessment.unknown_reason"
      />
      <template v-else>
        <p class="connection__state">
          <StateBadge :state="connection.assessment.value.state" />
          {{ t(`connections.state.${connection.assessment.value.state}`) }}
        </p>
        <ul class="connection__walk">
          <li>
            {{
              t("connections.distance", {
                ...metresRange(
                  connection.assessment.value.distance.start_m,
                  connection.assessment.value.distance.end_m,
                ),
              })
            }}
          </li>
          <li>
            {{
              t("connections.walkingTime", {
                ...minutesRange(
                  connection.assessment.value.walking_time.lower_s,
                  connection.assessment.value.walking_time.upper_s,
                ),
              })
            }}
          </li>
          <li class="connection__margin">
            {{
              t("connections.margin", {
                ...minutesRange(
                  connection.assessment.value.margin.lower_s,
                  connection.assessment.value.margin.upper_s,
                ),
              })
            }}
            <RangeBar
              :lower="connection.assessment.value.margin.lower_s"
              :upper="connection.assessment.value.margin.upper_s"
            />
          </li>
        </ul>
        <p v-if="connection.assessment.value.unconnected_pairs > 0" class="hint">
          {{ t("connections.unconnected", connection.assessment.value.unconnected_pairs) }}
        </p>
        <p v-if="connection.assessment.value.implausible_pairs > 0" class="hint">
          {{ t("connections.implausible", connection.assessment.value.implausible_pairs) }}
        </p>
        <ProvenanceNote
          v-if="connection.assessment.provenance"
          :provenance="connection.assessment.provenance"
        />
      </template>
    </template>
  </li>
</template>
