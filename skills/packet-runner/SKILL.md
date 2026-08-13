---
name: packet-runner
description: >-
  Orchestrate an explicitly authorized implementation goal by using the
  packets skill to plan parallel work, delegated agents to implement it, and
  bounded audit-fix iterations to reach integrated proof. Use when the user
  explicitly asks to start a goal and execute parallelizable work packets with
  model-specific planner, implementer, repairer, and auditor roles.
---

# Packet Runner

## Purpose

Use this skill when the user explicitly asks to plan and implement a bounded
objective through parallel work packets with an audit-fix convergence loop.

The user invocation authorizes this workflow only when it explicitly asks to
start or create a goal and supplies, selects, or unambiguously references a
concrete objective. Naming this skill or authorizing implementation alone does
not authorize goal creation. Do not create a goal from ambient conversation
context, and do not use this skill for planning-only, read-only, or
production-action requests unless the user explicitly includes those modes.

## Authority And Safety

- Repository policy, `AGENTS.md`, local skills, ownership records, and ADRs
  always override this global skill.
- This skill cannot change the main conversation model.
- It may request supported model overrides for spawned subagents only:
  - `gpt-5.6-sol`, medium effort, for packet design;
  - `gpt-5.6-terra`, low effort, for isolated implementation and repairs;
  - `gpt-5.6-sol`, low effort, for integration audit.
- Never silently substitute a different model or effort level. If an exact
  assignment is unavailable, stop before delegation, report the unavailable
  assignment, and obtain user approval for any fallback.
- State these assignments in the user-facing kickoff update.
- Never make production writes, deployments, branch deletion, force pushes,
  or other destructive actions unless separately authorized by the user.
- If the user asks only for packet design, stop after the packet manifest and
  do not create a goal or spawn implementation agents.
- Close completed subagents when their reports and changes have been integrated
  so stale agents do not consume the available concurrency.

## Required Invocation Inputs

Before starting, resolve these from the user's request or ask one concise
question when they cannot be safely determined:

- objective and observable acceptance criteria;
- implementation authority versus planning-only authority;
- explicit authority to start or create a goal;
- repository/worktree scope and comparison base;
- default non-goals and any user-provided time, token, or concurrency budget;
- commit policy; default: no commits unless the user explicitly authorizes
  them;
- whether production actions are authorized; default: `false`;
- maximum repair iterations after the initial audit; default: `3`, maximum:
  `3`.

## Role Profiles

Use functional role contracts, not character personas. A role defines
authority, required inputs, prohibited decisions, and the expected report.

### Coordinator

The main conversation agent owns user authority, packet-plan validation, goal
creation and status, dependency ordering, integration, conflict resolution,
finding classification, shared-file work, and final proof. It does not delegate
unresolved product, ownership, or source-of-truth decisions.

### Packet Planner

One `gpt-5.6-sol` agent at medium effort applies the repository's `packets`
skill in planning-only mode. It makes no implementation edits or commits and
does not create the goal. It returns the goal contract, packet manifest,
assumptions, and blockers.

### Implementer

A `gpt-5.6-terra` agent at low effort implements exactly one ready packet. It
may write only the packet's declared paths, may not broaden scope or decide
ownership, and returns its changed paths, authorized commit if any, proof
results, blockers, and remaining risk.

### Auditors

Use up to three independent `gpt-5.6-sol` agents at low effort when the
corresponding surfaces changed:

- a behavioral verifier checks acceptance criteria, regressions, and whether
  tests exercise observable behavior;
- a Python and module auditor applies `python-quality` and `business-module`
  where relevant; and
- an ownership auditor applies `ownership-registry-enforcement` when a registry
  exists and checks canonical ownership, all read and write paths, generated
  or derived representations, legacy fallbacks, and split-brain risk.

Auditors are read-only. Each must read its assigned skill before reviewing and
return evidence-backed, file-and-line findings. The coordinator deduplicates
and classifies their reports.

### Repairer

A `gpt-5.6-terra` agent at low effort repairs only accepted required findings
assigned to one narrow packet. It does not reinterpret or expand the finding
and returns the same evidence as an implementer.

### Role Handoff Contract

Every subagent prompt must state the role, objective, mode, pinned base,
allowed and prohibited paths, authoritative inputs, dependencies, acceptance
criteria, proof commands, stop conditions, and required report fields. Omitted
authority is not implied.

## Workflow

### 1. Packet Design

1. Read the repository's `AGENTS.md` hierarchy, policy, task router, and the
   repository-local packet skill if one exists.
2. Resolve the `packets` instructions in this order:
   - the repository-local packet skill selected by its router;
   - `${CODEX_HOME}/skills/packets/SKILL.md`; or
   - `~/.codex/skills/packets/SKILL.md`.
   Pass the resolved skill file explicitly to the planner. Do not assume it is
   available through implicit skill discovery. Stop if it cannot be resolved.
3. Spawn one `gpt-5.6-sol` agent at medium effort to apply the `packets`
   skill. Its scope is planning only.
4. Require a goal contract and machine-readable packet manifest with:
   - explicit acceptance criteria and non-goals;
   - exact, disjoint write and generated-path sets;
   - dependency-ordered parallel waves;
   - an integration packet owning shared files, generated artifacts, and final
     reconciliation;
   - proof commands mapped to behaviors; and
   - packet-specific hard blockers.
5. The coordinator validates that the graph is acyclic, every criterion is
   covered, same-wave writes do not overlap, and no packet contains an
   unresolved ownership or product decision.

### 2. Goal Creation

After the plan is accepted by the coordinator:

1. Inspect current goal state.
2. If an unfinished goal exists and matches the requested objective, continue
   it rather than creating another. If it conflicts, stop and ask the user
   which goal should remain active.
3. Otherwise create one goal using the manifest's objective. Pass a
   `token_budget` only when the user explicitly supplied one.
4. Preserve the supplied acceptance criteria, non-goals, mode, base,
   isolation, and final proof in the goal objective.

Do not create a goal when the invocation is planning-only. Do not substitute a
broader objective discovered during planning; classify it as required,
out-of-scope, or a scope change according to the packet contract.

### 3. Packet Implementation

Begin only after goal creation or matching-goal continuation succeeds.

1. Create or use clean isolated worktrees from the pinned base.
2. Spawn only ready, independent packets, up to the manifest's concurrency
   limit and normally no more than three at once.
3. Use `gpt-5.6-terra` at low effort for implementation agents.
4. Each agent receives only its packet's goal, allowed paths, prohibited
   scope, source-of-truth inputs, proof commands, and stop conditions.
5. Follow the declared commit policy. When commits are authorized, require one
   scoped commit per packet. Otherwise return the isolated changes without
   committing them. Always require a concise report containing changed paths,
   tests, findings, blockers, and remaining risk.
6. The coordinator integrates authorized commits or isolated change sets and
   runs integration checks. Shared registries, dependency injection, generated
   contracts, migrations, and other overlapping files must belong to a named
   integration packet executed by the coordinator unless repository policy
   explicitly permits another owner. Production remains outside packet
   authority.

### 4. Audit

After integration, spawn the smallest applicable set of auditor roles. Each
uses `gpt-5.6-sol` at low effort and performs a read-only, risk-first review of
the integrated diff and execution evidence.

Select the smallest applicable audit skills through the repository router:

- `business-module` for backend module boundaries, facades, ports, DTOs,
  dependency direction, or composition changes;
- `python-quality` for changed Python production or test code;
- `ownership-registry-enforcement` when an ownership registry exists and the
  changed behavior is represented there;
- the repository's relevant frontend, data, or operational skill when those
  surfaces changed.

The audit must verify:

- behavior and regression risks with file-and-line findings;
- that the ownership registry and generated registry artifacts are current
  where applicable;
- that all readers, writers, and live consumers use the declared owner and
  public contract;
- that derived representations remain explicitly derived and are refreshed
  through their canonical workflow;
- that fallback or compatibility paths do not independently decide business
  meaning;
- that no competing owner, current pointer, source of truth, or selection
  policy introduced split brain;
- that packet boundaries and generated artifacts remain coherent; and
- that tests prove behavior rather than only collection, formatting, or lint.

Return findings ordered by severity and classify each as:

- `required`: correctness, acceptance, ownership, split-brain, or mandatory
  quality-gate failure that must be repaired;
- `advisory`: a useful improvement that does not block the stated goal;
- `out_of_scope`: valid but outside the authorized objective; or
- `disputed`: material evidence conflicts and the coordinator must resolve it
  or ask the user.

A clean audit means no unresolved `required` or `disputed` findings. It must
still state advisory findings, residual test gaps, and remaining risk
explicitly.

### 5. Bounded Audit-Fix Loop

The first post-integration audit establishes the baseline and does not consume
a repair iteration. For each accepted `required` finding, create a narrowly
scoped repair packet.

1. Resolve every `disputed` finding from evidence. If a material dispute cannot
   be resolved, stop and ask the user; do not send it to a repairer or consume
   a repair iteration.
2. Use `gpt-5.6-terra` at low effort for disjoint repairs.
3. Integrate the repairs and rerun only affected proofs plus required
   downstream integration checks.
4. Repeat the applicable `gpt-5.6-sol` low-effort audits.
5. Count that repair and re-audit sequence as one repair iteration.
6. Stop successfully when no `required` or `disputed` findings remain and all
   goal acceptance criteria have evidence.

Maximum repair iterations: `3`. Never conceal, downgrade, or relabel findings
to satisfy the cap. If required findings remain after the third re-audit, do
not begin a fourth repair. Stop and report the unresolved findings, their
impact, attempted repairs, and the precise user authority or external change
needed to proceed.

## Completion

Mark the goal complete only when all of the following are true:

- every packet mapped to a required acceptance criterion has passed;
- the integration packet and required final gates have passed;
- the final audit reports no unresolved `required` correctness, ownership,
  split-brain, or mandatory quality findings;
- the final audit reports no unresolved `disputed` findings;
- any registry updates and declared generated artifacts are present and valid;
- the final diff contains only integrated, in-scope work; and
- production actions, if requested, have their own backup, verification, and
  rollback evidence.

Otherwise keep the goal active. Mark it blocked only when the goal API's
repeated-blocker threshold has independently been satisfied; exhausting the
three repair iterations does not by itself satisfy that threshold.

## Suggested User Invocation

```text
Use packet-runner to implement <objective>.
Start a goal and execute the packets. Scoped packet commits are authorized.
Do not deploy or write to production.
```

For production work, users must add explicit deployment or publication
authority; it is never implied by this skill.
