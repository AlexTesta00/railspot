# Review protocol

How independent reviews (Claude, ChatGPT or a human reviewer) are requested, performed and
recorded. The goal is a read that is not anchored on the author's own summary.

## When a review is required

- At the end of every sprint, before the Project Owner approves the next one.
- Before merging a pull request that changes an API contract, a data model, a mathematical model,
  security-relevant code, CI/CD or release configuration.
- For every new or superseded ADR.

## What the requester provides

1. The handoff ([`HANDOFF.md`](HANDOFF.md)) with branch and commit SHA.
2. The exact diff range to review (for example `git diff 0.0.1..<sha>` or the pull request).
3. The questions the author wants answered, if any.

Reviewers read the code and the diff themselves; the handoff is context, not evidence.

## Checklist

| Area               | Questions                                                                                     |
| ------------------ | --------------------------------------------------------------------------------------------- |
| Correctness        | Does it do what the acceptance criteria say? Edge cases, time zones, DST, midnight, units?    |
| Tests              | Do tests fail without the change? Are invariants property-tested? Any test only for coverage? |
| Contracts          | Is `openapi.json` regenerated? Is the change backward compatible within `/api/v1`?            |
| Data integrity     | Any invented, simulated or stale data presented as real? Provenance and validity kept?        |
| Security           | Input validation, least privilege, secrets, injection, SSRF, CSP, dependency risk?            |
| Privacy            | Personal data collected, logged or retained? Consent and retention defined?                   |
| Architecture       | Domain still free of framework, database and network imports? Unjustified abstraction?        |
| Operability        | Errors handled and logged without personal data? Configuration documented?                    |
| Documentation      | README, ADRs, handoff and decision log updated?                                               |
| Definition of Done | Every item of the Definition of Done in [`AGENTS.md`](../../AGENTS.md) satisfied?             |

## Severity

- **Blocker** — wrong behaviour, data-integrity or security defect, broken contract: must be fixed
  before merge or release.
- **Major** — significant risk or maintainability problem: fix in the same pull request unless the
  Project Owner accepts a tracked follow-up.
- **Minor** — should be improved; may be tracked as an issue.
- **Nit** — optional style or wording remark.

## Report format

```text
Review of <branch or PR> at <commit SHA> — <reviewer> — <date>
Scope: <diff range>
Verdict: approve | approve with follow-ups | changes requested

1. [Blocker|Major|Minor|Nit] <file>:<line> — <finding>
   Why it matters: <consequence, with a concrete scenario>
   Suggested fix: <optional>
```

## After the review

The author answers every finding (fixed in `<sha>`, tracked in `#issue`, or rejected with a reason).
Accepted risks and decisions are added to [`DECISIONS.md`](DECISIONS.md); a reviewer's proposal
never overrides a decision already approved by the Project Owner.
