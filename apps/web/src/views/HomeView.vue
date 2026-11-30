<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { RouterLink } from "vue-router";

import ServiceStatus from "@/components/ServiceStatus.vue";

const { t } = useI18n();
</script>

<template>
  <section aria-labelledby="home-heading">
    <h1 id="home-heading">{{ t("home.heading") }}</h1>
    <p class="lead">{{ t("home.tagline") }}</p>
    <section aria-labelledby="flows-heading">
      <h2 id="flows-heading">{{ t("home.flowsHeading") }}</h2>
      <ul class="flows">
        <li>
          <RouterLink :to="{ name: 'stations' }">{{ t("home.flows.stations") }}</RouterLink>
        </li>
        <li>
          <RouterLink :to="{ name: 'trains' }">{{ t("home.flows.trains") }}</RouterLink>
        </li>
        <li>
          <RouterLink :to="{ name: 'connections' }">{{ t("home.flows.connections") }}</RouterLink>
        </li>
      </ul>
    </section>
    <ServiceStatus />
  </section>
</template>
