/**
 * semantic-release configuration (docs/architecture/adr/0005-versioning-and-release-process.md).
 *
 * Git tags are the single source of released versions. They carry no "v" prefix; the first one,
 * 0.0.1, was created by hand because semantic-release always starts at 1.0.0. Nothing is published
 * to npm or PyPI and no commit is pushed back to main, so releases work with branch protection.
 *
 * @type {import("semantic-release").GlobalConfig}
 */
export default {
  branches: ["main"],
  tagFormat: "${version}",
  plugins: [
    // Standard SemVer rules: fix/perf -> patch, feat -> minor, BREAKING CHANGE -> major.
    ["@semantic-release/commit-analyzer", { preset: "conventionalcommits" }],
    ["@semantic-release/release-notes-generator", { preset: "conventionalcommits" }],
    [
      "@semantic-release/github",
      {
        // No comments or labels on released issues and pull requests; a failed release still
        // opens an issue so that it cannot go unnoticed.
        successComment: false,
        releasedLabels: false,
      },
    ],
  ],
};
