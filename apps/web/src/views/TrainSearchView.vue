<script setup lang="ts">
import type { TrainRunList } from "@railspot/api-client";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";

import { trainRuns } from "@/api/railspot";
import AttributionList from "@/components/AttributionList.vue";
import ResultState from "@/components/ResultState.vue";
import TrainRunCard from "@/components/train/TrainRunCard.vue";
import { useRequest } from "@/composables/useRequest";
import { serviceDay, todayInItaly } from "@/format";

/** A public train number: letters and digits (the API normalises leading zeros and case). */
const TRAIN_NUMBER = /^[0-9A-Za-z]{1,10}$/;
const SERVICE_DATE = /^\d{4}-\d{2}-\d{2}$/;

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const search = useRequest<TrainRunList>();

const number = ref("");
const date = ref(todayInItaly());
const error = ref<string | null>(null);

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

const asked = computed(() => ({
  number: text(route.query.numero),
  date: SERVICE_DATE.test(text(route.query.data)) ? text(route.query.data) : todayInItaly(),
}));

function load(): void {
  const { number: wanted, date: day } = asked.value;
  if (!TRAIN_NUMBER.test(wanted)) {
    search.reset();
    return;
  }
  void search.run(() => trainRuns(wanted, day));
}

watch(
  asked,
  (query) => {
    number.value = query.number;
    date.value = query.date;
    load();
  },
  { immediate: true },
);

async function submit(): Promise<void> {
  const wanted = number.value.trim();
  if (!TRAIN_NUMBER.test(wanted)) {
    error.value = t("trains.search.invalidNumber");
    return;
  }
  if (!SERVICE_DATE.test(date.value)) {
    error.value = t("trains.search.invalidDate");
    return;
  }
  error.value = null;
  if (wanted === asked.value.number && date.value === asked.value.date) {
    load();
    return;
  }
  await router.push({ name: "trains", query: { numero: wanted, data: date.value } });
}

/** Why an answer has no run: no timetable covers the date, or none has this number. */
function emptyMessage(data: TrainRunList): string {
  return data.timetables.some((timetable) => timetable.covers_service_date)
    ? t("trains.noRun", { number: data.number, day: serviceDay(data.service_date) })
    : t("trains.notCovered", { day: serviceDay(data.service_date) });
}
</script>

<template>
  <section aria-labelledby="trains-heading">
    <h1 id="trains-heading">{{ t("trains.search.heading") }}</h1>
    <form role="search" novalidate @submit.prevent="submit">
      <div class="field">
        <label for="train-number">{{ t("trains.search.number") }}</label>
        <input
          id="train-number"
          v-model="number"
          type="text"
          name="numero"
          inputmode="text"
          autocomplete="off"
          maxlength="10"
          :aria-invalid="error !== null"
          aria-describedby="train-number-hint"
        />
        <p id="train-number-hint" class="hint">{{ t("trains.search.numberHint") }}</p>
      </div>
      <div class="field">
        <label for="train-date">{{ t("trains.search.date") }}</label>
        <input id="train-date" v-model="date" type="date" name="data" />
      </div>
      <p v-if="error !== null" role="alert" class="field-error">{{ error }}</p>
      <button type="submit">{{ t("trains.search.submit") }}</button>
    </form>

    <ResultState
      v-if="search.result.value !== undefined"
      :result="search.result.value"
      @retry="load"
    >
      <template #default="{ data }">
        <p role="status">
          {{ data.runs.length === 0 ? emptyMessage(data) : t("trains.found", data.runs.length) }}
        </p>
        <TrainRunCard
          v-for="(run, index) in data.runs"
          :key="`${run.numbers.join('-')}-${index}`"
          :run="run"
          :heading-id="`train-run-${index}`"
        />
        <AttributionList :attributions="data.attributions" />
      </template>
    </ResultState>
  </section>
</template>
