<script setup lang="ts">
import { useI18n } from "vue-i18n";

import ServiceStatus from "@/components/ServiceStatus.vue";

const { t } = useI18n();
</script>

<template>
  <section aria-labelledby="home-heading">
    <h1 id="home-heading">{{ t("home.heading") }}</h1>
    <p class="lead">{{ t("home.tagline") }}</p>
    <ServiceStatus />
  </section>
</template>
