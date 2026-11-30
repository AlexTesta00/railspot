<script setup lang="ts">
import type { ConnectionList, StationDetail } from "@railspot/api-client";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";

import { connections, station } from "@/api/railspot";
import AttributionList from "@/components/AttributionList.vue";
import ArrivalSection from "@/components/connections/ArrivalSection.vue";
import StationPicker from "@/components/connections/StationPicker.vue";
import type { ChosenStation } from "@/components/connections/types";
import ProvenanceNote from "@/components/ProvenanceNote.vue";
import ResultState from "@/components/ResultState.vue";
import { useRequest } from "@/composables/useRequest";
import { kilometresPerHourRange, serviceDay, todayInItaly } from "@/format";

const TRAIN_NUMBER = /^[0-9A-Za-z]{1,10}$/;
const SERVICE_DATE = /^\d{4}-\d{2}-\d{2}$/;
const STATION_ID = /^[a-z0-9]+(-[a-z0-9]+)*$/;
/** Windows offered, in minutes; the API accepts 1 to 120. */
const WINDOWS = [15, 30, 60, 90, 120] as const;
const DEFAULT_WINDOW = 60;

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const search = useRequest<ConnectionList>();
const named = useRequest<StationDetail>();

const number = ref("");
const date = ref(todayInItaly());
const windowMinutes = ref<number>(DEFAULT_WINDOW);
const chosen = ref<ChosenStation | null>(null);
const error = ref<string | null>(null);

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

const asked = computed(() => {
  const minutes = Number(text(route.query.finestra));
  return {
    number: text(route.query.numero),
    date: SERVICE_DATE.test(text(route.query.data)) ? text(route.query.data) : todayInItaly(),
    station: STATION_ID.test(text(route.query.stazione)) ? text(route.query.stazione) : "",
    window: (WINDOWS as readonly number[]).includes(minutes) ? minutes : DEFAULT_WINDOW,
  };
});

function load(): void {
  const query = asked.value;
  if (!TRAIN_NUMBER.test(query.number) || query.station === "") {
    search.reset();
    return;
  }
  void search.run(() => connections(query.number, query.date, query.station, query.window));
}

watch(
  asked,
  async (query, previous) => {
    number.value = query.number;
    date.value = query.date;
    windowMinutes.value = query.window;
    load();
    if (query.station === "") {
      chosen.value = null;
    } else if (query.station !== previous?.station && chosen.value?.id !== query.station) {
      await named.run(() => station(query.station));
      const outcome = named.result.value;
      chosen.value =
        outcome?.kind === "ok"
          ? {
              id: outcome.data.station.id,
              name: outcome.data.station.name.value ?? outcome.data.station.id,
            }
          : null;
    }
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
  if (chosen.value === null) {
    error.value = t("connections.station.missing");
    return;
  }
  error.value = null;
  const query = {
    numero: wanted,
    data: date.value,
    stazione: chosen.value.id,
    finestra: String(windowMinutes.value),
  };
  const same =
    wanted === asked.value.number &&
    date.value === asked.value.date &&
    chosen.value.id === asked.value.station &&
    windowMinutes.value === asked.value.window;
  if (same) {
    load();
    return;
  }
  await router.push({ name: "connections", query });
}

/** Whether any window of the answer uses a live time: the notice changes with it. */
function usesLiveTimes(data: ConnectionList): boolean {
  return data.arrivals.some(
    (arrival) =>
      arrival.arrival.basis === "live" ||
      arrival.connections.some((connection) => connection.departure.basis === "live"),
  );
}
</script>

<template>
  <section aria-labelledby="connections-heading">
    <h1 id="connections-heading">{{ t("connections.heading") }}</h1>
    <form novalidate @submit.prevent="submit">
      <div class="field">
        <label for="connection-number">{{ t("connections.number") }}</label>
        <input
          id="connection-number"
          v-model="number"
          type="text"
          autocomplete="off"
          maxlength="10"
          aria-describedby="connection-number-hint"
        />
        <p id="connection-number-hint" class="hint">{{ t("connections.numberHint") }}</p>
      </div>
      <div class="field">
        <label for="connection-date">{{ t("trains.search.date") }}</label>
        <input id="connection-date" v-model="date" type="date" />
      </div>
      <StationPicker :chosen="chosen" @choose="chosen = $event" />
      <div class="field">
        <label for="connection-window">{{ t("connections.windowLabel") }}</label>
        <select id="connection-window" v-model.number="windowMinutes">
          <option v-for="minutes in WINDOWS" :key="minutes" :value="minutes">
            {{ t("connections.windowOption", { minutes }) }}
          </option>
        </select>
      </div>
      <p v-if="error !== null" role="alert" class="field-error">{{ error }}</p>
      <button type="submit">{{ t("connections.submit") }}</button>
    </form>

    <ResultState
      v-if="search.result.value !== undefined"
      :result="search.result.value"
      :not-found-message="t('station.notFound')"
      @retry="load"
    >
      <template #default="{ data }">
        <p class="notice">
          <strong>{{
            usesLiveTimes(data) ? t("connections.noticeLive") : t("connections.noticeSchedule")
          }}</strong>
        </p>
        <details>
          <summary>{{ t("common.technicalDetail") }}</summary>
          <p lang="en">{{ data.notice }}</p>
        </details>
        <p role="status">
          {{
            data.arrivals.length === 0
              ? t("connections.noArrival", {
                  number: data.number,
                  station: chosen?.name ?? data.station_id,
                  day: serviceDay(data.service_date),
                })
              : t("connections.found", data.arrivals.length)
          }}
        </p>
        <ArrivalSection
          v-for="(arrival, index) in data.arrivals"
          :key="index"
          :arrival="arrival"
          :window-minutes="data.window_minutes"
          :heading-id="`arrival-${index}`"
        />
        <p class="hint">
          {{
            t(
              "connections.speeds",
              kilometresPerHourRange(
                data.walking_speeds.value.slow_m_s,
                data.walking_speeds.value.fast_m_s,
              ),
            )
          }}
        </p>
        <ProvenanceNote :provenance="data.walking_speeds.provenance" />
        <AttributionList :attributions="data.attributions" />
      </template>
    </ResultState>
  </section>
</template>
