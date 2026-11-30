<script setup lang="ts">
import type { StationList } from "@railspot/api-client";
import { ref } from "vue";
import { useI18n } from "vue-i18n";

import { stationsNamed } from "@/api/railspot";
import type { ChosenStation } from "@/components/connections/types";
import ResultState from "@/components/ResultState.vue";
import { useRequest } from "@/composables/useRequest";

const MIN_QUERY_LENGTH = 2;

defineProps<{ chosen: ChosenStation | null }>();

const emit = defineEmits<{ choose: [station: ChosenStation | null] }>();

const { t } = useI18n();
const search = useRequest<StationList>();
const text = ref("");
const error = ref<string | null>(null);

function find(): void {
  const query = text.value.trim();
  if (query.length < MIN_QUERY_LENGTH) {
    error.value = t("stations.search.tooShort", { count: MIN_QUERY_LENGTH });
    return;
  }
  error.value = null;
  void search.run(() => stationsNamed(query));
}

function choose(id: string, name: string): void {
  search.reset();
  text.value = "";
  emit("choose", { id, name });
}
</script>

<template>
  <fieldset class="station-picker">
    <legend>{{ t("connections.station.legend") }}</legend>
    <p v-if="chosen !== null" class="station-picker__chosen">
      {{ t("connections.station.chosen", { name: chosen.name }) }}
      <button type="button" @click="emit('choose', null)">
        {{ t("connections.station.change") }}
      </button>
    </p>
    <template v-else>
      <div class="field">
        <label for="connection-station">{{ t("stations.search.label") }}</label>
        <input
          id="connection-station"
          v-model="text"
          type="search"
          autocomplete="off"
          maxlength="100"
          :aria-invalid="error !== null"
          @keydown.enter.prevent="find"
        />
      </div>
      <p v-if="error !== null" role="alert" class="field-error">{{ error }}</p>
      <button type="button" @click="find">{{ t("connections.station.find") }}</button>
      <ResultState
        v-if="search.result.value !== undefined"
        :result="search.result.value"
        @retry="find"
      >
        <template #default="{ data }">
          <p role="status">{{ t("stations.search.found", data.results.length) }}</p>
          <ul class="station-picker__matches">
            <li v-for="match in data.results" :key="match.station.id">
              <button
                type="button"
                @click="choose(match.station.id, match.station.name.value ?? match.station.id)"
              >
                {{ match.station.name.value ?? match.station.id }}
              </button>
            </li>
          </ul>
        </template>
      </ResultState>
    </template>
  </fieldset>
</template>
