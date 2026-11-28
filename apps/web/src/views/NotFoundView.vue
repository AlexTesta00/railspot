<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { RouterLink } from "vue-router";

const { t } = useI18n();
</script>

<template>
  <section aria-labelledby="not-found-heading">
    <h1 id="not-found-heading">{{ t("notFound.heading") }}</h1>
    <p>{{ t("notFound.description") }}</p>
    <RouterLink to="/">{{ t("notFound.backHome") }}</RouterLink>
  </section>
</template>
