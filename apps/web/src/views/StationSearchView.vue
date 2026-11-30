<script setup lang="ts">
import type { StationList } from "@railspot/api-client";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { RouterLink, useRoute, useRouter } from "vue-router";

import { stationsNamed } from "@/api/railspot";
import AttributionList from "@/components/AttributionList.vue";
import ResultState from "@/components/ResultState.vue";
import { useRequest } from "@/composables/useRequest";

/** Fewest letters or digits of a name search (the API's own limit). */
const MIN_QUERY_LENGTH = 2;
const MAX_QUERY_LENGTH = 100;

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const search = useRequest<StationList>();

const text = ref("");
const error = ref<string | null>(null);

function queryOf(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

function load(query: string): void {
  if (query.length < MIN_QUERY_LENGTH) {
    search.reset();
    return;
  }
  void search.run(() => stationsNamed(query));
}

watch(
  () => queryOf(route.query.q),
  (query) => {
    text.value = query;
    load(query);
  },
  { immediate: true },
);

async function submit(): Promise<void> {
  const query = text.value.trim();
  if (query.length < MIN_QUERY_LENGTH) {
    error.value = t("stations.search.tooShort", { count: MIN_QUERY_LENGTH });
    return;
  }
  error.value = null;
  if (query === queryOf(route.query.q)) {
    load(query);
    return;
  }
  await router.push({ name: "stations", query: { q: query } });
}

function retry(): void {
  load(queryOf(route.query.q));
}
</script>

<template>
  <section aria-labelledby="stations-heading">
    <h1 id="stations-heading">{{ t("stations.search.heading") }}</h1>
    <form role="search" novalidate @submit.prevent="submit">
      <label for="station-name">{{ t("stations.search.label") }}</label>
      <input
        id="station-name"
        v-model="text"
        type="search"
        name="q"
        autocomplete="off"
        :maxlength="MAX_QUERY_LENGTH"
        :aria-invalid="error !== null"
        :aria-describedby="error === null ? 'station-name-hint' : 'station-name-error'"
      />
      <p id="station-name-hint" class="hint">{{ t("stations.search.hint") }}</p>
      <p v-if="error !== null" id="station-name-error" role="alert" class="field-error">
        {{ error }}
      </p>
      <button type="submit">{{ t("stations.search.submit") }}</button>
    </form>

    <ResultState
      v-if="search.result.value !== undefined"
      :result="search.result.value"
      @retry="retry"
    >
      <template #default="{ data }">
        <p role="status">{{ t("stations.search.found", data.results.length) }}</p>
        <ul v-if="data.results.length > 0" class="station-list">
          <li v-for="match in data.results" :key="match.station.id">
            <RouterLink :to="{ name: 'station', params: { id: match.station.id } }">
              {{ match.station.name.value ?? match.station.id }}
            </RouterLink>
            <span v-if="match.station.pilot" class="badge">{{ t("stations.pilot") }}</span>
          </li>
        </ul>
        <AttributionList :attributions="data.attributions" />
      </template>
    </ResultState>
  </section>
</template>
