<script setup lang="ts" generic="T">
import { useI18n } from "vue-i18n";

import type { ApiResult } from "@/api/results";
import { clockTime } from "@/format";

const props = defineProps<{
  /** The outcome of the request; `null` while it is in flight. */
  result: ApiResult<T> | null;
  /** What to say when the resource does not exist; a generic message otherwise. */
  notFoundMessage?: string;
}>();

const emit = defineEmits<{ retry: [] }>();

defineSlots<{ default(props: { data: T }): unknown }>();

const { t } = useI18n();

/** What to say about an outcome without data. */
function problem(kind: Exclude<ApiResult<T>["kind"], "ok">): string {
  switch (kind) {
    case "not-found":
      return props.notFoundMessage ?? t("common.notFound");
    case "invalid":
      return t("common.invalid");
    case "rate-limited":
      return t("common.rateLimited");
    case "unavailable":
      return t("common.unavailable");
  }
}
</script>

<template>
  <p v-if="result === null" role="status" class="result-state">{{ t("common.loading") }}</p>
  <template v-else-if="result.kind === 'ok'">
    <div v-if="result.savedAt !== undefined" role="status" class="saved-result">
      <p>{{ t("common.saved", { time: clockTime(result.savedAt) }) }}</p>
      <button type="button" @click="emit('retry')">{{ t("common.retry") }}</button>
    </div>
    <slot :data="result.data" />
  </template>
  <div v-else role="alert" class="result-state result-state--problem">
    <p>{{ problem(result.kind) }}</p>
    <button
      v-if="result.kind === 'unavailable' || result.kind === 'rate-limited'"
      type="button"
      @click="emit('retry')"
    >
      {{ t("common.retry") }}
    </button>
  </div>
</template>
