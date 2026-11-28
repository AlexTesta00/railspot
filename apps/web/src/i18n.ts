import { createI18n } from "vue-i18n";

import it from "@/locales/it.json";

/** Shape of the message catalogue. Italian is the reference locale every other locale mirrors. */
export type MessageSchema = typeof it;

declare module "vue-i18n" {
  // Augmentation point of vue-i18n: makes every `t()` key type-checked against the catalogue.
  // eslint-disable-next-line @typescript-eslint/no-empty-object-type -- required declaration-merging shape
  export interface DefineLocaleMessage extends MessageSchema {}
}

export const i18n = createI18n<[MessageSchema], "it", false>({
  legacy: false,
  locale: "it",
  fallbackLocale: "it",
  messages: { it },
});
