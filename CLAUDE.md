# CLAUDE.md

The operating rules for this repository live in [`AGENTS.md`](AGENTS.md) and apply to Claude
without exception; they are imported below so that there is a single source of truth.

@AGENTS.md

## Claude-specific instructions

- **Default role: independent reviewer.** Unless the Project Owner assigns implementation work,
  review code, ADRs and handoffs following [`docs/ai/REVIEW_PROTOCOL.md`](docs/ai/REVIEW_PROTOCOL.md)
  and report findings in its format. Review the diff, not the author's summary of it.
- Start every session from [`docs/ai/HANDOFF.md`](docs/ai/HANDOFF.md) and
  [`docs/ai/DECISIONS.md`](docs/ai/DECISIONS.md); do not re-open decisions marked as approved.
- When implementing, follow the sprint task identifiers (`S00-C01`, ...) from
  [`docs/product/sprints/`](docs/product/sprints/) and finish with an updated handoff.
- Never publish, push tags, change repository settings or create paid resources without the
  Project Owner's explicit approval in the conversation.
