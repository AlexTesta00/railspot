<script setup lang="ts">
import type { StationPath } from "@railspot/api-client";
import { ref } from "vue";
import { useI18n } from "vue-i18n";

import { walk } from "@/api/railspot";
import ProvenanceNote from "@/components/ProvenanceNote.vue";
import ResultState from "@/components/ResultState.vue";
import UnknownValue from "@/components/UnknownValue.vue";
import WalkRoute from "@/components/station/WalkRoute.vue";
import { useRequest } from "@/composables/useRequest";
import { wholeNumber } from "@/format";

const props = defineProps<{ stationId: string; tracks: readonly string[] }>();

const emit = defineEmits<{ answered: [answer: StationPath] }>();

const { t } = useI18n();
const request = useRequest<StationPath>();

const from = ref(props.tracks[0] ?? "");
const to = ref(props.tracks[1] ?? props.tracks[0] ?? "");
const stepFree = ref(false);

/** Why there is no walk: the map gives none, or gives one too long to be credible. */
function unknownMessage(answer: StationPath): string {
  const check = answer.check.value;
  if (check?.plausible !== false) {
    return t("walk.unknown");
  }
  return t("walk.implausible", {
    length: wholeNumber(check.length_m),
    distance: wholeNumber(check.distance_m),
    limit: wholeNumber(check.limit_m),
  });
}

async function find(): Promise<void> {
  await request.run(() => walk(props.stationId, from.value, to.value, stepFree.value));
  const outcome = request.result.value;
  if (outcome?.kind === "ok") {
    emit("answered", outcome.data);
  }
}
</script>

<template>
  <form class="walk-finder" @submit.prevent="find">
    <div class="field">
      <label for="walk-from">{{ t("walk.from") }}</label>
      <select id="walk-from" v-model="from">
        <option v-for="track in tracks" :key="track" :value="track">
          {{ t("walk.track", { track }) }}
        </option>
      </select>
    </div>
    <div class="field">
      <label for="walk-to">{{ t("walk.to") }}</label>
      <select id="walk-to" v-model="to">
        <option v-for="track in tracks" :key="track" :value="track">
          {{ t("walk.track", { track }) }}
        </option>
      </select>
    </div>
    <div class="field field--inline">
      <input id="walk-step-free" v-model="stepFree" type="checkbox" />
      <label for="walk-step-free">{{ t("walk.stepFree") }}</label>
    </div>
    <button type="submit">{{ t("walk.submit") }}</button>
  </form>

  <ResultState
    v-if="request.result.value !== undefined"
    :result="request.result.value"
    @retry="find"
  >
    <template #default="{ data }">
      <div role="status">
        <UnknownValue
          v-if="data.path.value === null"
          :message="unknownMessage(data)"
          :reason="data.path.unknown_reason"
        />
        <template v-else>
          <p class="walk-length">
            {{ t("walk.length", { length: wholeNumber(data.path.value.length_m) }) }}
          </p>
          <ul class="walk-steps">
            <li>{{ t("walk.stairs", data.path.value.stairs) }}</li>
            <li>{{ t("walk.escalators", data.path.value.escalators) }}</li>
            <li>{{ t("walk.lifts", data.path.value.lifts) }}</li>
          </ul>
          <WalkRoute
            v-if="data.path.value.steps.length > 0"
            :steps="data.path.value.steps"
            :from="data.from_track"
            :to="data.to_track"
          />
          <p v-else-if="data.from_track === data.to_track" class="hint">
            {{ t("walk.route.here", { track: data.to_track }) }}
          </p>
          <p v-else class="hint">
            {{ t("walk.route.samePlatform", { from: data.from_track, to: data.to_track }) }}
          </p>
        </template>
      </div>
      <p class="hint">{{ t("walk.note") }}</p>
      <ProvenanceNote v-if="data.path.provenance" :provenance="data.path.provenance" />
      <ProvenanceNote v-else-if="data.check.provenance" :provenance="data.check.provenance" />
    </template>
  </ResultState>
</template>
