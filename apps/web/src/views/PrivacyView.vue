<script setup lang="ts">
/**
 * What RailSpot processes today (S10-C06). It states facts of the current implementation and what
 * is still undecided; it claims no compliance (D-0015, D-0025).
 */
import { useI18n } from "vue-i18n";

const { t } = useI18n();
</script>

<template>
  <section class="privacy" aria-labelledby="privacy-heading">
    <h1 id="privacy-heading">{{ t("privacy.heading") }}</h1>
    <p class="lead">{{ t("privacy.intro") }}</p>

    <h2>{{ t("privacy.notCollected.heading") }}</h2>
    <ul>
      <li>{{ t("privacy.notCollected.account") }}</li>
      <li>{{ t("privacy.notCollected.cookies") }}</li>
      <li>{{ t("privacy.notCollected.tracking") }}</li>
      <li>{{ t("privacy.notCollected.location") }}</li>
    </ul>

    <h2>{{ t("privacy.requests.heading") }}</h2>
    <p>{{ t("privacy.requests.searches") }}</p>
    <p>{{ t("privacy.requests.address") }}</p>
    <p>{{ t("privacy.requests.offline") }}</p>
    <p>{{ t("privacy.requests.hosting") }}</p>

    <h2>{{ t("privacy.reports.heading") }}</h2>
    <ul>
      <li>{{ t("privacy.reports.kept") }}</li>
      <li>{{ t("privacy.reports.notKept") }}</li>
      <li>{{ t("privacy.reports.retention") }}</li>
      <li>{{ t("privacy.reports.use") }}</li>
      <li>{{ t("privacy.reports.anonymous") }}</li>
    </ul>

    <h2>{{ t("privacy.open.heading") }}</h2>
    <p>{{ t("privacy.open.text") }}</p>
  </section>
</template>
