<script setup lang="ts">
/**
 * A walk between two platforms step by step (ADR-0024), worded in Italian from the API's
 * structured steps: only what the map says, no walking time.
 */
import type { WalkStepModel } from "@railspot/api-client";
import { useI18n } from "vue-i18n";

import { listed, wholeNumber } from "@/format";

defineProps<{
  steps: readonly WalkStepModel[];
  /** The track the walk starts from. */
  from: string;
  /** The track the walk ends at. */
  to: string;
}>();

const { t } = useI18n();

/** What the passenger does in a step, in words. */
function describe(step: WalkStepModel): string {
  const length = wholeNumber(step.length_m);
  switch (step.kind) {
    case "walk":
      if (step.tracks.length > 0) {
        return t("walk.route.along", { length, tracks: listed(step.tracks) }, step.tracks.length);
      }
      if (step.passage !== null) {
        return t(`walk.route.${step.passage}`, { length });
      }
      return t("walk.route.walk", { length });
    case "stairs":
      return t(`walk.route.stairs.${step.incline ?? "unknown"}`);
    case "escalator":
      return t(`walk.route.escalator.${step.incline ?? "unknown"}`);
    case "lift":
      return t("walk.route.lift");
  }
}
</script>

<template>
  <section class="walk-route" aria-labelledby="walk-route-heading">
    <h3 id="walk-route-heading">{{ t("walk.route.heading") }}</h3>
    <!-- role="list" keeps the list semantics that some browsers drop without list markers. -->
    <ol class="walk-route__steps" role="list">
      <li v-for="(step, index) in steps" :key="index">{{ describe(step) }}</li>
      <li class="walk-route__arrival">{{ t("walk.route.arrival", { track: to }) }}</li>
    </ol>
    <p class="hint">{{ t("walk.route.start", { track: from }) }}</p>
  </section>
</template>
