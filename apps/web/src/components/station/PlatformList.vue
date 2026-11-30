<script setup lang="ts">
import type { SourcedPlatformEdges } from "@railspot/api-client";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

import ProvenanceNote from "@/components/ProvenanceNote.vue";
import UnknownValue from "@/components/UnknownValue.vue";
import { wholeNumber } from "@/format";

const props = defineProps<{ platforms: SourcedPlatformEdges }>();

const { t } = useI18n();

/** Platform edges in the order of their tracks ("2" before "10"). */
const edges = computed(() =>
  [...(props.platforms.value ?? [])].sort((first, second) =>
    first.track.localeCompare(second.track, undefined, { numeric: true }),
  ),
);
</script>

<template>
  <UnknownValue
    v-if="platforms.value === null"
    :message="t('platforms.unknown')"
    :reason="platforms.unknown_reason"
  />
  <template v-else>
    <ul class="platform-list">
      <li v-for="(edge, index) in edges" :key="`${edge.track}-${index}`">
        {{ t("platforms.edge", { track: edge.track, length: wholeNumber(edge.length_m) }) }}
      </li>
    </ul>
    <p class="hint">{{ t("platforms.note") }}</p>
    <ProvenanceNote v-if="platforms.provenance" :provenance="platforms.provenance" />
  </template>
</template>
