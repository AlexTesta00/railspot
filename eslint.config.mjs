/**
 * ESLint flat configuration for every TypeScript, Vue and JavaScript file of the monorepo.
 *
 * TypeScript and Vue sources use the type-aware `strict` and `stylistic` presets of
 * typescript-eslint. Plain JavaScript files are configuration only and are linted without type
 * information. Formatting belongs to Prettier: eslint-config-prettier disables overlapping rules.
 */
import { vueTsConfigs, withVueTs } from "@vue/eslint-config-typescript";
import prettier from "eslint-config-prettier/flat";
import pluginPlaywright from "eslint-plugin-playwright";
import pluginVue from "eslint-plugin-vue";
import { globalIgnores } from "eslint/config";

export default withVueTs(
  { rootDir: import.meta.dirname },
  globalIgnores([
    "**/dist/",
    "**/coverage/",
    "**/playwright-report/",
    "**/test-results/",
    ".venv/",
    "apps/api/",
    // Generated from the OpenAPI contract; verified by its drift test instead.
    "packages/api-client/src/generated/",
  ]),
  pluginVue.configs["flat/recommended"],
  vueTsConfigs.strictTypeChecked,
  vueTsConfigs.stylisticTypeChecked,
  { ...pluginPlaywright.configs["flat/recommended"], files: ["tests/e2e/**/*.ts"] },
  vueTsConfigs.disableTypeChecked.map((config) => ({ ...config, files: ["**/*.{js,mjs,cjs}"] })),
  {
    name: "railspot/conventions",
    linterOptions: { reportUnusedDisableDirectives: "error" },
    rules: {
      // Every suppression must say why (see AGENTS.md, "No unjustified error suppression").
      "@typescript-eslint/ban-ts-comment": ["error", { minimumDescriptionLength: 10 }],
      "vue/block-lang": ["error", { script: { lang: "ts" } }],
      "vue/component-api-style": ["error", ["script-setup"]],
      "vue/no-unused-refs": "error",
      "vue/require-typed-ref": "error",
    },
  },
  prettier,
);
