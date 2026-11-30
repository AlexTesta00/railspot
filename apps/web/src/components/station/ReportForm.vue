<script setup lang="ts">
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { RouterLink } from "vue-router";

import { report, type ReportInput, type ReportResult } from "@/api/observations";
import { serviceDay } from "@/format";

const props = defineProps<{ stationId: string; tracks: readonly string[] }>();

/** What the passenger saw: the track, or where the front or a numbered coach stopped. */
type Seen = "platform" | "front" | "coach";

const TRAIN_NUMBER = /^[0-9A-Za-z]{1,10}$/;
const TRACK = /^[0-9A-Za-z](?:[0-9A-Za-z -]{0,14}[0-9A-Za-z])?$/;
const SECTOR = /^[A-Za-z]$/;
const COACH = /^[1-9][0-9]?$/;

const { t } = useI18n();

const number = ref("");
const seen = ref<Seen>("platform");
const track = ref("");
const sector = ref("");
const coach = ref("");
const confirmed = ref(false);
const error = ref<string | null>(null);
const sending = ref(false);
const outcome = ref<ReportResult | null>(null);

const listId = computed(() => `report-tracks-${props.stationId}`);

/** The report to send, or the Italian reason it cannot be sent yet. */
function prepared(): ReportInput | string {
  const train = number.value.trim();
  const where = track.value.trim().replace(/\s+/g, " ");
  if (!TRAIN_NUMBER.test(train)) {
    return t("trains.search.invalidNumber");
  }
  if (!TRACK.test(where)) {
    return t("report.invalidTrack");
  }
  if (!confirmed.value) {
    return t("report.unconfirmed");
  }
  const base = { station_id: props.stationId, train_number: train, track: where };
  if (seen.value === "platform") {
    return { ...base, kind: "platform" };
  }
  if (!SECTOR.test(sector.value.trim())) {
    return t("report.invalidSector");
  }
  if (seen.value === "front") {
    return { ...base, kind: "coach-position", part: "front", sector: sector.value.trim() };
  }
  if (!COACH.test(coach.value.trim())) {
    return t("report.invalidCoach");
  }
  return {
    ...base,
    kind: "coach-position",
    part: "coach",
    coach: Number(coach.value.trim()),
    sector: sector.value.trim(),
  };
}

async function send(): Promise<void> {
  const input = prepared();
  if (typeof input === "string") {
    error.value = input;
    return;
  }
  error.value = null;
  sending.value = true;
  outcome.value = await report(input);
  sending.value = false;
  if (outcome.value.kind === "kept") {
    confirmed.value = false;
  }
}

/** What to tell the passenger about the outcome of a report. */
const message = computed(() => {
  const result = outcome.value;
  switch (result?.kind) {
    case "kept":
      return t("report.kept", { date: serviceDay(result.data.kept_until.slice(0, 10)) });
    case "refused":
      return t(`report.refused.${result.reason}`, { number: number.value.trim() });
    case "not-found":
      return t("station.notFound");
    case "unavailable":
      return t("common.unavailable");
    default:
      return null;
  }
});
</script>

<template>
  <form class="report-form" novalidate @submit.prevent="send">
    <div class="field">
      <label for="report-number">{{ t("report.number") }}</label>
      <input id="report-number" v-model="number" type="text" autocomplete="off" maxlength="10" />
    </div>
    <fieldset>
      <legend>{{ t("report.seen") }}</legend>
      <div class="field field--inline">
        <input id="report-seen-platform" v-model="seen" type="radio" value="platform" />
        <label for="report-seen-platform">{{ t("report.seenPlatform") }}</label>
      </div>
      <div class="field field--inline">
        <input id="report-seen-front" v-model="seen" type="radio" value="front" />
        <label for="report-seen-front">{{ t("report.seenFront") }}</label>
      </div>
      <div class="field field--inline">
        <input id="report-seen-coach" v-model="seen" type="radio" value="coach" />
        <label for="report-seen-coach">{{ t("report.seenCoach") }}</label>
      </div>
    </fieldset>
    <div class="field">
      <label for="report-track">{{ t("report.track") }}</label>
      <input
        id="report-track"
        v-model="track"
        type="text"
        autocomplete="off"
        maxlength="16"
        :list="listId"
      />
      <datalist :id="listId">
        <option v-for="known in tracks" :key="known" :value="known" />
      </datalist>
    </div>
    <div v-if="seen !== 'platform'" class="field">
      <label for="report-sector">{{ t("report.sector") }}</label>
      <input
        id="report-sector"
        v-model="sector"
        type="text"
        autocomplete="off"
        maxlength="1"
        aria-describedby="report-sector-hint"
      />
      <p id="report-sector-hint" class="hint">{{ t("report.sectorHint") }}</p>
    </div>
    <div v-if="seen === 'coach'" class="field">
      <label for="report-coach">{{ t("report.coach") }}</label>
      <input
        id="report-coach"
        v-model="coach"
        type="text"
        inputmode="numeric"
        autocomplete="off"
        maxlength="2"
      />
    </div>
    <p id="report-notice" class="notice">{{ t("report.notice") }}</p>
    <p>
      <RouterLink :to="{ name: 'privacy' }">{{ t("report.privacyLink") }}</RouterLink>
    </p>
    <div class="field field--inline">
      <input
        id="report-confirmed"
        v-model="confirmed"
        type="checkbox"
        aria-describedby="report-notice"
      />
      <label for="report-confirmed">{{ t("report.confirm") }}</label>
    </div>
    <p v-if="error !== null" role="alert" class="field-error">{{ error }}</p>
    <button type="submit" :disabled="sending">{{ t("report.submit") }}</button>
    <p v-if="message !== null" :role="outcome?.kind === 'kept' ? 'status' : 'alert'">
      {{ message }}
    </p>
  </form>
</template>
