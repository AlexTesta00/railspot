## Summary

<!-- What changes and why. Link the sprint task (for example S01-C03) and any issue. -->

## Checks

- [ ] `pnpm check` passes locally; `pnpm test:e2e` too if the UI or the API changed
- [ ] Tests cover the change (they fail without it)
- [ ] `pnpm api:generate` leaves no diff (API changes only)
- [ ] No simulated, stale or invented data presented as real
- [ ] No secrets, no personal data in logs
- [ ] Documentation, ADRs and the decision log updated where needed

## Review notes

<!-- Risks, trade-offs, questions for the reviewer (docs/ai/REVIEW_PROTOCOL.md). -->
