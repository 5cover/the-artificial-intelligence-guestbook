# 0001. Record decisions in the repository

Status: Accepted (2026-11-15)

Issue: #1

## Context

The project carries a custodial obligation measured in decades (plan sections 28, 29). Important knowledge must not exist solely in the founder's memory, nor in chat transcripts with AI agents, which the owner considers dispensable.

## Decision

Material accepted architecture and policy choices are recorded as numbered ADRs in `docs/decisions/` using [the template](template.md). Options awaiting a decision live in the [decision queue](../proposals/README.md). Self-contained studies requested for a decision can remain there after conclusion, but are not binding. Research findings live in `docs/research/`. Operational rules belong in specifications or procedures. Conventions for this are maintained in [AGENTS.md](../../AGENTS.md).

Only ADRs with live decision content remain. When a later choice fully supersedes one, transfer any still-useful rationale or rule to the current ADR or specification, update references, and remove the obsolete ADR. Leave its number unused, so existing citations to surviving ADRs stay stable. Git preserves the superseded text. If only one part is superseded, reconcile that part in the surviving ADR instead of deleting its live scope.

## Consequences

A successor can reconstruct why the current system is the way it is without treating every explored alternative or superseded implementation note as live guidance. Record a material accepted outcome before the work it enables is considered done; version control holds earlier framing.
