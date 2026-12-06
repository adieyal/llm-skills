# assumption-audit

An Agent Skill that audits code for the bug patterns described in the "Make the Assumption Explicit" series: places where code relies on a business assumption nobody wrote down.

It searches for candidates, checks each against the conditions that make it safe, and reports only findings it can back with a concrete failing scenario. Business rules it can't determine from the code come back as questions.

## Install

```sh
npx skills add adieyal/llm-skills --skill assumption-audit --agent <claude-code|codex> --global --yes
```

Then ask your agent to "run an assumption audit on <path>".

Searches use `rg` (ripgrep).

## Contents

- `SKILL.md`: the audit process and report format.
- `references/patterns.md`: one entry per article, with the assumption, code smells, search commands, when the smell is safe, what proves a bug, and the fix ladder.

## Limits

Search finds candidates, not bugs, and several patterns can only be found by reading the code. Expect most candidates to be dismissed. The audit is read-only unless you ask for fixes.
