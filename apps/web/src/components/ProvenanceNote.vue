<script setup lang="ts">
import type { ProvenanceModel } from "@railspot/api-client";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

import { dateAndTime } from "@/format";

const props = defineProps<{ provenance: ProvenanceModel }>();

const { t } = useI18n();

/** When the source measured the value if it says so, otherwise when RailSpot obtained it. */
const when = computed(() =>
  props.provenance.observed_at
    ? t("provenance.observed", { when: dateAndTime(props.provenance.observed_at) })
    : t("provenance.obtained", { when: dateAndTime(props.provenance.retrieved_at) }),
);
</script>

<template>
  <p class="provenance-note">
    {{ t("provenance.source", { source: provenance.source }) }} ·
    {{ t(`provenance.status.${provenance.status}`) }} · {{ when }}
  </p>
</template>
