<script setup lang="ts">
import type { ArrivalConnectionsModel } from "@railspot/api-client";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

import ConnectionCard from "@/components/connections/ConnectionCard.vue";
import ProvenanceNote from "@/components/ProvenanceNote.vue";
import UnknownValue from "@/components/UnknownValue.vue";
import { clockTime } from "@/format";

const props = defineProps<{
  arrival: ArrivalConnectionsModel;
  windowMinutes: number;
  headingId: string;
}>();

const { t } = useI18n();

const heading = computed(() => {
  const { run, call } = props.arrival;
  return t("connections.arrival", {
    train: t("trains.run", { numbers: run.numbers.join(" / ") }),
    station: call.stop.name,
    time: call.arrival === null ? "" : clockTime(call.arrival),
  });
});

/** The arrival the windows count from, when the live data move it or rule it out. */
const liveArrival = computed(() => {
  const { arrival: used, live } = props.arrival;
  if (used.basis === "scheduled") {
    return null;
  }
  if (used.instant === null) {
    return live.value?.cancelled === true
      ? t("connections.arrivalCancelled")
      : t("connections.arrivalSkipped");
  }
  return t("connections.arrivalExpected", { time: clockTime(used.instant) });
});
</script>

<template>
  <section class="arrival" :aria-labelledby="headingId">
    <h2 :id="headingId">{{ heading }}</h2>
    <p v-if="liveArrival !== null">
      <strong>{{ liveArrival }}</strong>
    </p>
    <UnknownValue
      v-else-if="arrival.live.value === null"
      :message="t('connections.arrivalOnSchedule')"
      :reason="arrival.live.unknown_reason"
    />
    <p v-else>{{ t("connections.arrivalStale") }}</p>
    <ProvenanceNote v-if="arrival.live.provenance" :provenance="arrival.live.provenance" />
    <p v-if="arrival.arrival.instant !== null && arrival.connections.length === 0" role="status">
      {{ t("connections.none", { minutes: windowMinutes }) }}
    </p>
    <ul v-else-if="arrival.connections.length > 0" class="connection-list">
      <ConnectionCard
        v-for="(connection, index) in arrival.connections"
        :key="`${connection.run.numbers.join('-')}-${index}`"
        :connection="connection"
      />
    </ul>
  </section>
</template>
