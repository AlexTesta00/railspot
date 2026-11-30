<script setup lang="ts">
import type {
  AttributionModel,
  CoverageModel,
  StationDetail,
  StationPath,
  StationPlatforms,
} from "@railspot/api-client";
import { computed, shallowRef, watch } from "vue";
import { useI18n } from "vue-i18n";
import { RouterLink, useRoute } from "vue-router";

import { coverage, platforms, station } from "@/api/railspot";
import AttributionList from "@/components/AttributionList.vue";
import ResultState from "@/components/ResultState.vue";
import CoverageList from "@/components/station/CoverageList.vue";
import PlatformList from "@/components/station/PlatformList.vue";
import ReportForm from "@/components/station/ReportForm.vue";
import WalkFinder from "@/components/station/WalkFinder.vue";
import { useRequest } from "@/composables/useRequest";

const { t } = useI18n();
const route = useRoute();

const detail = useRequest<StationDetail>();
const covered = useRequest<CoverageModel>();
const layout = useRequest<StationPlatforms>();
const lastWalk = shallowRef<StationPath | null>(null);

const stationId = computed(() => String(route.params.id));

function load(): void {
  const id = stationId.value;
  lastWalk.value = null;
  void detail.run(() => station(id));
  void covered.run(() => coverage(id));
  void layout.run(() => platforms(id));
}

watch(stationId, load, { immediate: true });

const name = computed(() => {
  const outcome = detail.result.value;
  return outcome?.kind === "ok"
    ? (outcome.data.station.name.value ?? outcome.data.station.id)
    : null;
});

/** Tracks with a mapped platform, in order, for the walk between two of them. */
const tracks = computed(() => {
  const outcome = layout.result.value;
  const edges = outcome?.kind === "ok" ? (outcome.data.platforms.value ?? []) : [];
  return [...new Set(edges.map((edge) => edge.track))].sort((first, second) =>
    first.localeCompare(second, undefined, { numeric: true }),
  );
});

/** Every credit of the answers shown, once per source. */
const attributions = computed(() => {
  const credits: AttributionModel[] = [];
  for (const outcome of [detail.result.value, layout.result.value]) {
    if (outcome?.kind === "ok") {
      credits.push(...outcome.data.attributions);
    }
  }
  credits.push(...(lastWalk.value?.attributions ?? []));
  return [...new Map(credits.map((credit) => [credit.source, credit])).values()];
});
</script>

<template>
  <article aria-labelledby="station-heading">
    <h1 id="station-heading">{{ name ?? t("station.heading") }}</h1>
    <ResultState
      v-if="detail.result.value !== undefined"
      :result="detail.result.value"
      :not-found-message="t('station.notFound')"
      @retry="load"
    >
      <template #default>
        <section aria-labelledby="coverage-heading">
          <h2 id="coverage-heading">{{ t("coverage.heading") }}</h2>
          <ResultState
            v-if="covered.result.value !== undefined"
            :result="covered.result.value"
            @retry="load"
          >
            <template #default="{ data }">
              <CoverageList :coverage="data" />
            </template>
          </ResultState>
        </section>

        <section aria-labelledby="platforms-heading">
          <h2 id="platforms-heading">{{ t("platforms.heading") }}</h2>
          <ResultState
            v-if="layout.result.value !== undefined"
            :result="layout.result.value"
            @retry="load"
          >
            <template #default="{ data }">
              <PlatformList :platforms="data.platforms" />
            </template>
          </ResultState>
        </section>

        <section v-if="tracks.length > 0" aria-labelledby="walk-heading">
          <h2 id="walk-heading">{{ t("walk.heading") }}</h2>
          <WalkFinder
            :key="stationId"
            :station-id="stationId"
            :tracks="tracks"
            @answered="lastWalk = $event"
          />
        </section>

        <section aria-labelledby="report-heading">
          <h2 id="report-heading">{{ t("report.heading") }}</h2>
          <p>{{ t("report.intro") }}</p>
          <ReportForm :key="stationId" :station-id="stationId" :tracks="tracks" />
        </section>

        <p>
          <RouterLink :to="{ name: 'connections', query: { stazione: stationId } }">
            {{ t("station.connectionsLink") }}
          </RouterLink>
        </p>
        <AttributionList :attributions="attributions" />
      </template>
    </ResultState>
  </article>
</template>
