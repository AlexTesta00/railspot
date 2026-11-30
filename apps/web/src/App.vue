<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { RouterLink, RouterView } from "vue-router";

const { t } = useI18n();
</script>

<template>
  <a class="skip-link" href="#main-content">{{ t("app.skipToContent") }}</a>
  <header class="app-header">
    <div class="app-header__inner">
      <RouterLink class="app-name" to="/" :aria-label="t('app.homeLink')">
        <!-- The mark of the identity (ADR-0022): a spot on a rail, on a yellow tile. -->
        <svg
          class="app-mark"
          width="32"
          height="32"
          viewBox="0 0 56 56"
          aria-hidden="true"
          focusable="false"
        >
          <rect class="app-mark__tile" width="56" height="56" rx="12" />
          <rect class="app-mark__rail" x="25" y="8" width="6" height="40" rx="3" />
          <circle class="app-mark__rail" cx="28" cy="22" r="9" />
          <circle class="app-mark__tile" cx="28" cy="22" r="4" />
        </svg>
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
    </div>
  </header>
  <main id="main-content" class="app-main" tabindex="-1">
    <RouterView />
  </main>
  <footer class="app-footer">
    <div class="app-footer__inner">
      <p>{{ t("app.developmentNotice") }}</p>
      <p>
        <RouterLink :to="{ name: 'privacy' }">{{ t("app.privacyLink") }}</RouterLink>
      </p>
    </div>
  </footer>
</template>
