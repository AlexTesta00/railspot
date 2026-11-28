/**
 * Conventional Commits policy (see CONTRIBUTING.md).
 *
 * Scopes are an explicit allow-list so that history and release notes stay navigable.
 * Extend the list in the same pull request that introduces a new module or area.
 *
 * @type {import("@commitlint/types").UserConfig}
 */
export default {
  extends: ["@commitlint/config-conventional"],
  rules: {
    "scope-empty": [2, "never"],
    "scope-enum": [
      2,
      "always",
      [
        // Repository-wide concerns
        "repo",
        "deps",
        "github",
        "ci",
        "release",
        "security",
        "docker",
        // Applications and packages
        "api",
        "web",
        "api-client",
        "e2e",
        "tools",
        // Product domains (introduced progressively, see docs/product/ROADMAP.md)
        "domain",
        "prediction",
        "routing",
        "transfer",
        "stations",
        "trains",
        "providers",
        "data",
        "auth",
        "billing",
        // Documentation areas
        "docs",
        "ai",
        "architecture",
        "product",
        "design",
        "business",
        "research",
      ],
    ],
  },
};
