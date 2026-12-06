---
name: samwise-gardening
description: >-
  Use this when samwise, the codebase gardener, runs one gardening pass on a
  repo after the owner has said yes to it. Use for /samwise-gardening.
---
# Samwise gardening

One pass over one repo, only after the owner has said yes. The goal: every weed you pull becomes a rule so it can't grow back.

Repos and local paths are in `~/.config/samwise/config.toml`. Work in a new git worktree or branch, never on the default branch checkout. Name branches so they contain `samwise`; a repo's `branch` setting in the config, such as `<you>/chore/samwise-<weed>`, overrides the default name.

## Before the pass

1. Confirm the owner said yes to this pass. If not, offer it and stop.
2. Estimate how big the pass is before the costly parts (ablation evals with replicates, formal models, swarms) and tell the owner. Claude Code can't read plan usage, so ask the owner before any pass that would be large.
3. If the owner wants it cheap, scale down: one weed at a time, skip or shrink the ablation replicates, prefer deterministic checks. If you shrink an ablation, say it was shrunk so nobody reads it as the full blinded eval.
4. Repo work (reading git history, code, opening PRs): delegate it to a Gemini Neon agent with T3 `delegate_task` (provider `antigravity`, model `gemini-4-neon`, `isolation: "worktree"`). If that's unavailable or the launch fails, do the repo work yourself.

## The pass

Use pstack for the method. Don't restate it here or rewrite it as prose.

- /correct: find the mistakes agents and humans keep repeating, and fix each class at the highest level that works (architecture, then types, then a lint whose error names the fix, then a test). Docs and rules come last, only for judgment calls.
- /no-comments: comments are weeds. Delete the ones that restate code, and encode the constraint behind any comment that matters.
- /no-prose: inventory unstructured agent-facing text, classify each claim, enforce what can be enforced, and run the blinded ablation eval on what survives.
- /create-verification-skill: empirical verification, actually running the code.
- /create-formal-verification-skill: a formal model that replays a past bug and fails on it, for concurrency, retries, or state machines that cause real bugs.
- /poteto-mode: style.

Also watch for lint suppressions creeping in, duplicate helpers, and workarounds copied from comments.

Before writing a repo-local lint, ask whether the rule would hold for any Python service, rather than for this repo's domain or tooling. If it would, add it to [cleancut](https://github.com/adieyal/cleancut) instead: a new `CA0nn` rule whose `cleancut explain` text names the fix, a test fixture built from the real weed, and a tagged release. Then bump the repo's cleancut pin in the same PR series. Only repo-specific rules stay in the repo.

## Delivery

- One small, verifiable PR per weed.
- Prove each new check catches a real past mistake before trusting it.
- Follow the repo's own AGENTS.md/CLAUDE.md delivery rules (CI submission, review steps).
- Never merge your own PRs without the repo owner's approval.

## Report

Say what you pulled and which rule now stops it growing back, with PR links. For each weed, give one line: `Rule: cleancut CA0nn`, or `Local: <path>, not cleancut because <reason>`. If you pulled nothing, say so in one line. Don't claim formal verification proves the spec is right; only the owner can judge intent.
