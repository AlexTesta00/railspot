<script setup lang="ts">
import type { TrainRunModel } from "@railspot/api-client";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

import ProvenanceNote from "@/components/ProvenanceNote.vue";
import CallList from "@/components/train/CallList.vue";
import LiveStatus from "@/components/train/LiveStatus.vue";
import UnknownValue from "@/components/UnknownValue.vue";

const props = defineProps<{ run: TrainRunModel; headingId: string }>();

const { t } = useI18n();

/** Operator, line and destination, as far as the timetable gives them. */
const route = computed(() =>
  [
    props.run.operator,
    props.run.route,
    props.run.headsign === null ? null : t("trains.towards", { headsign: props.run.headsign }),
  ]
    .filter((part) => part !== null)
    .join(" · "),
);

/** The reason every platform is unknown, when none is known: said once for the run. */
const platformsUnknown = computed(() =>
  props.run.calls.every((call) => call.platform.value === null)
    ? (props.run.calls[0]?.platform.unknown_reason ?? null)
    : null,
);
</script>

<template>
  <article class="train-run" :aria-labelledby="headingId">
    <h2 :id="headingId">{{ t("trains.run", { numbers: run.numbers.join(" / ") }) }}</h2>
    <p class="train-run__route">{{ route }}</p>
    <LiveStatus :live="run.live" />
    <CallList :calls="run.calls" :live="run.live.value" />
    <UnknownValue
      v-if="platformsUnknown !== null"
      :message="t('trains.platformsUnknown')"
      :reason="platformsUnknown"
    />
    <ProvenanceNote :provenance="run.provenance" />
  </article>
</template>
