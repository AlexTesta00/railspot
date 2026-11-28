<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";

import { fetchServiceStatus, type ServiceStatus } from "@/api/serviceStatus";

const { t } = useI18n();

/** `null` while the first check is in flight. */
const status = ref<ServiceStatus | null>(null);

onMounted(async () => {
  status.value = await fetchServiceStatus();
});
</script>

<template>
  <section class="service-status" aria-labelledby="service-status-heading">
    <h2 id="service-status-heading">{{ t("serviceStatus.heading") }}</h2>
    <!-- A polite live region: assistive technologies announce the result when it arrives. -->
    <p role="status">
      <template v-if="status === null">{{ t("serviceStatus.checking") }}</template>
      <template v-else-if="status.kind === 'online'">
        {{ t("serviceStatus.online", { version: status.version }) }}
      </template>
      <template v-else>{{ t("serviceStatus.unavailable") }}</template>
    </p>
  </section>
</template>
