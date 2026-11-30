<script setup lang="ts">
import type { AttributionModel } from "@railspot/api-client";
import { useI18n } from "vue-i18n";

defineProps<{ attributions: readonly AttributionModel[] }>();

const { t } = useI18n();
</script>

<template>
  <aside v-if="attributions.length > 0" class="attributions" :aria-label="t('common.attributions')">
    <h2 class="attributions__heading">{{ t("common.attributions") }}</h2>
    <ul>
      <li v-for="attribution in attributions" :key="attribution.source">
        {{ attribution.text }}
        <template v-if="attribution.licence_url">
          (<a :href="attribution.licence_url" rel="license noopener">{{ attribution.licence }}</a
          >)
        </template>
        <template v-else>({{ attribution.licence }})</template>
      </li>
    </ul>
  </aside>
</template>
