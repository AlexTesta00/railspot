<script setup lang="ts">
/**
 * The state of a connection as a badge: a label and an icon, never its colour alone (ADR-0022).
 */
import type { ConnectionState } from "@railspot/api-client";
import { useI18n } from "vue-i18n";

defineProps<{ state: ConnectionState }>();

const { t } = useI18n();
</script>

<template>
  <span class="state-badge" :class="`state-badge--${state}`">
    <svg
      class="state-badge__icon"
      width="18"
      height="18"
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
    >
      <path v-if="state === 'fits'" d="M5 12.5l4.5 4.5L19 7.5" />
      <template v-else-if="state === 'depends'">
        <path d="M12 4l9 16H3z" />
        <path d="M12 10v4M12 17h.01" />
      </template>
      <path v-else d="M6 6l12 12M18 6L6 18" />
    </svg>
    {{ t(`connections.stateLabel.${state}`) }}<span class="visually-hidden">.</span>
  </span>
</template>
