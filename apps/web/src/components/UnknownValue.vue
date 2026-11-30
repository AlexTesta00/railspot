<script setup lang="ts">
import { useI18n } from "vue-i18n";

defineProps<{
  /** What is unknown, in Italian. */
  message: string;
  /** The reason the API gives, in English, shown as a technical detail. */
  reason?: string | null;
}>();

const { t } = useI18n();
</script>

<template>
  <div class="unknown-value">
    <p>{{ message }}</p>
    <details v-if="reason">
      <summary>{{ t("common.technicalDetail") }}</summary>
      <p lang="en">{{ reason }}</p>
    </details>
  </div>
</template>
