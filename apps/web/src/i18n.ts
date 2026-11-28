import { createI18n } from "vue-i18n";

import it from "@/locales/it.json";

/** Shape of the message catalogue. Italian is the reference locale every other locale mirrors. */
export type MessageSchema = typeof it;

declare module "vue-i18n" {
  // Augmentation point of vue-i18n: makes every `t()` key type-checked against the catalogue.
  // eslint-disable-next-line @typescript-eslint/no-empty-object-type -- required declaration-merging shape
  export interface DefineLocaleMessage extends MessageSchema {}
}

// Composition API mode is selected by the `__VUE_I18N_LEGACY_API__: false` compile-time flag
// (vite.config.ts) rather than by the `legacy` option, deprecated since vue-i18n 11.
export const i18n = createI18n<[MessageSchema], "it", false>({
  locale: "it",
  fallbackLocale: "it",
  messages: { it },
});
