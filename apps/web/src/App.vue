<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { RouterLink, RouterView } from "vue-router";

const { t } = useI18n();
</script>

<template>
  <a class="skip-link" href="#main-content">{{ t("app.skipToContent") }}</a>
  <header class="app-header">
    <RouterLink class="app-name" to="/" :aria-label="t('app.homeLink')">
      {{ t("app.name") }}
    </RouterLink>
    <nav :aria-label="t('nav.label')">
      <ul class="app-nav">
        <li>
          <RouterLink :to="{ name: 'stations' }">{{ t("nav.stations") }}</RouterLink>
        </li>
        <li>
          <RouterLink :to="{ name: 'trains' }">{{ t("nav.trains") }}</RouterLink>
        </li>
        <li>
          <RouterLink :to="{ name: 'connections' }">{{ t("nav.connections") }}</RouterLink>
        </li>
      </ul>
    </nav>
  </header>
  <main id="main-content" class="app-main" tabindex="-1">
    <RouterView />
  </main>
  <footer class="app-footer">
    <p>{{ t("app.developmentNotice") }}</p>
    <p>
      <RouterLink :to="{ name: 'privacy' }">{{ t("app.privacyLink") }}</RouterLink>
    </p>
  </footer>
</template>
