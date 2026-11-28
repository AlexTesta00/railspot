# ADR-0001: Record architecture decisions

- Status: Accepted
- Date: 2026-11-28
- Deciders: Project Owner; proposed by the coding agent

## Context

Several humans and AI agents work on RailSpot without talking to each other directly. Decisions
must survive the conversation in which they were taken, and later contributors must be able to tell
what was decided, why, and which alternatives were rejected.

## Decision

Significant technical decisions are recorded as Architecture Decision Records in this directory,
one file per decision, named `NNNN-short-title.md`, with the sections Context, Decision,
Consequences and Alternatives considered. An accepted ADR is never rewritten: a new ADR supersedes
it and both statuses are updated. Every ADR is listed in the decision log
([`docs/ai/DECISIONS.md`](../../ai/DECISIONS.md)), which also records smaller decisions.

A decision is significant when it is costly to reverse, affects several modules, constrains
contracts or data, has cost or legal consequences, or changes a quality threshold.

## Consequences

- Reviewers can challenge a decision by pointing to its ADR instead of re-deriving it.
- Decisions with costs, commercial constraints or major architectural impact stay "Proposed" until
  the Project Owner approves them.

## Alternatives considered

- Decisions only in commit messages or pull requests: not discoverable and easily lost.
- A single growing architecture document: hides history and the reasons behind changes.
