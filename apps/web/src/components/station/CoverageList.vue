<script setup lang="ts">
import type { CoverageModel } from "@railspot/api-client";
import { useI18n } from "vue-i18n";

import UnknownValue from "@/components/UnknownValue.vue";
import { serviceDay } from "@/format";

defineProps<{ coverage: CoverageModel }>();

const { t } = useI18n();
</script>

<template>
  <dl class="coverage-list">
    <template v-for="entry in coverage.entries" :key="entry.dimension">
      <dt>{{ t(`coverage.dimension.${entry.dimension}`) }}</dt>
      <dd>
        <UnknownValue :message="t(`coverage.status.${entry.status}`)" :reason="entry.note" />
      </dd>
    </template>
  </dl>
  <p class="hint">{{ t("coverage.asOf", { date: serviceDay(coverage.as_of) }) }}</p>
</template>
