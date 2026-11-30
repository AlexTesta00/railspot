import { createApp } from "vue";

import App from "@/App.vue";
import { i18n } from "@/i18n";
import { createAppRouter } from "@/router";

// The identity's tokens and fonts (ADR-0022), served by RailSpot itself, before its styles.
import "@railspot/design-tokens/tokens.css";
import "@fontsource/atkinson-hyperlegible-next/400.css";
import "@fontsource/atkinson-hyperlegible-next/700.css";
import "@fontsource/atkinson-hyperlegible-mono/400.css";
import "@fontsource/atkinson-hyperlegible-mono/700.css";
import "@/styles/base.css";

createApp(App).use(i18n).use(createAppRouter()).mount("#app");

// Use without a network (ADR-0023), in production builds, where the service worker exists. The
// application works the same without it, so a refused registration (some private modes refuse
// service workers) only means no offline use.
if (import.meta.env.PROD && "serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => undefined);
}
