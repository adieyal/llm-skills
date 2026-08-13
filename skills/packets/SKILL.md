---
name: packets
description: >-
  Compile an authorized objective into an approved, independently verifiable
  packet manifest. Use when the user asks for a packet plan, parallelizable
  implementation breakdown, execution-ready manifest, or drift review. This
  skill designs intent but never creates goals or executes implementation.
---

# Packets

Compile an authorized objective into the smallest executable packet manifest.
The manifest owns immutable approved intent; `packet-goal` owns runtime state,
delegation, retries, audits, and completion.

This skill writes `.agent-packets/<plan-id>.yaml`. The manifest, not an inline
response, is the canonical deliverable. Do not create goals, spawn agents,
track packet runtime state, retry work, or execute implementation.

## Inputs

Resolve from repository evidence before asking the user:

- objective, observable acceptance criteria, and non-goals;
- authority, ownership records, ADRs, and public contracts;
- comparison base and worktree isolation;
- commit and production policy;
- final behavioral proof; and
- plan-specific execution overrides or approval boundaries.

Read the active `AGENTS.md` hierarchy, local task router, and only the relevant
ownership and validation guidance. Repository-local policy overrides this skill.
Do not silently choose unresolved behavior, ownership, public contracts,
destructive actions, or production authority.

## Lifecycle

Every manifest has a stable plan ID, revision, and one immutable lifecycle:

- `proposed`: normal planner output; not executable.
- `approved`: executable by `packet-goal` after explicit implementation authority.
- `superseded`: permanently replaced by a named successor; not executable.

Create `proposed` plans by default. Set `approved` only when the user
explicitly authorizes an immediately executable plan. Runtime states do not
belong in the manifest; `.agent-runs/<plan-id>.yaml` owns them.

## Plan Construction

1. Assign stable IDs to acceptance criteria, such as `AC-01`.
2. Create the fewest coherent packets; every packet advances one or more IDs.
3. Give each packet exact authority, dependencies, source-of-truth references,
   required changes, exclusions, proof, and mechanical stop conditions.
4. Declare dependencies as the canonical concurrency representation. Derive
   waves from them; never hand-author a conflicting parallel schedule.
5. Include an integration packet only when shared-file reconciliation,
   cross-packet wiring, generation, or cross-boundary work requires it. Use a
   proof-only integration phase otherwise.
6. Retain only execution settings that genuinely vary by plan.
7. Write the manifest and run `packet-plan validate <path>` before returning.

Packets may be concurrent only when dependencies, allowed/generated paths,
shared resources, and decision authority are disjoint. Do not split work merely
to increase agent count. Do not create speculative cleanup, migration,
compatibility, documentation, or abstraction packets.

## Proof

Proof entries need a stable ID, exact command, acceptance-criterion IDs, named
risks, phase (`packet`, `integration`, or `final`), and expected exit code.
Behavioral evidence is required; lint, formatting, collection, source review,
or generated-file cleanliness alone do not prove changed behavior.

Use `stop_if` only for mechanical authority, write-set, base, or external
access blockers. Ordinary test failures are recoverable execution events owned
by `packet-goal`.

## Execution Handoff

This skill does not create goals, spawn or close agents, select ready packets,
track runtime state, retry failures, pause or resume, ingest results, run audit
loops, or determine implementation completion. `packet-goal` owns all of that.

The manifest must be sufficient for an orchestrator to execute without
reconstructing intent from conversation history. It may contain only
goal-specific execution overrides, not generic runner policy.

## Output

Return only:

- manifest path and lifecycle status;
- objective, packet count, and derived-wave summary;
- unresolved blockers or material risks; and
- the next approval or execution command.

Do not paste the full manifest unless the user requests it. Do not call a plan
execution-ready unless deterministic validation passes.

## Hard Rules

- Do not execute implementation or invoke a Codex goal.
- Do not include runtime packet status, retries, or agent state.
- Do not silently expand scope or invent a new objective.
- Do not duplicate generic orchestrator policy in the manifest.
- Do not claim approval or readiness when validation fails.
- Do not allow commits or production actions unless explicitly authorized.

Use `references/manifest-contract.md` for manifest fields,
`references/packet-design-guidance.md` for packet boundaries, and
`references/proof-design.md` only when designing proof.
