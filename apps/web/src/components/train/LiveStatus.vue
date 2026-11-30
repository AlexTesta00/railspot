<script setup lang="ts">
import type { SourcedLiveRun } from "@railspot/api-client";
import { useI18n } from "vue-i18n";

import ProvenanceNote from "@/components/ProvenanceNote.vue";
import UnknownValue from "@/components/UnknownValue.vue";
import { ageMinutes } from "@/format";

defineProps<{ live: SourcedLiveRun }>();

const { t } = useI18n();
</script>

<template>
  <div class="live-status" :class="live.value ? `live-status--${live.value.freshness}` : null">
    <UnknownValue
      v-if="live.value === null"
      :message="t('live.none')"
      :reason="live.unknown_reason"
    />
    <template v-else>
      <p v-if="live.value.freshness === 'fresh'">
        {{ t("live.fresh", ageMinutes(live.value.age_s)) }}
      </p>
      <p v-else>
        <strong>{{ t("live.stale", ageMinutes(live.value.age_s)) }}</strong>
      </p>
      <p v-if="live.value.cancelled">
        <strong>{{ t("live.cancelled") }}</strong>
      </p>
      <ProvenanceNote v-if="live.provenance" :provenance="live.provenance" />
    </template>
  </div>
</template>
