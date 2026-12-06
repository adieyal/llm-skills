---
name: assumption-audit
description: Audit code for places where it silently bets on an unstated business assumption, such as prices without units, "best match" treated as identity, missing treated as deleted, empty input that wipes data, retries that repeat business events, or rules implemented differently in two places. Use when reviewing a module or diff for data-correctness bugs, auditing importers, syncs, jobs and delete paths, or looking for siblings of a bug after an incident. Reports only findings backed by a concrete failing scenario, and turns unknown business rules into questions.
---

# Assumption audit

Most production bugs in business software are not bad arithmetic. The code does exactly what it says, but it says it under an assumption nobody wrote down: that two prices share a unit, that a missing row was deleted, that a retry is harmless. This skill finds those assumptions, proves which ones fail, and names the business concept that should be made explicit.

The patterns come from the "Make the Assumption Explicit" series. `references/patterns.md` has one entry per article: the assumption, the code smells, search commands, when the smell is safe, what proves a bug, and the fix ladder.

## Inputs

- **Scope:** a path, a module, a diff or a PR. Default to the current diff if there is one, otherwise ask.
- **Focus (optional):** pattern numbers or themes ("deletion", "matching"). Default is all patterns.

## Process

### 1. Map the scope
Before searching, find out what the code is for. Read the models or schema in scope and list:
- where data **enters** (importers, API handlers, webhooks, file uploads, sync jobs),
- where it is **written or deleted** (save paths, bulk updates, cleanup jobs, migrations),
- where the same business number or rule is **computed** (application code, SQL, reports, exports, frontend).

These three lists are where the patterns live. In a large codebase, audit them first and go wider only if time allows.

### 2. Generate candidates
For each pattern in focus, run its **Search** commands from `references/patterns.md`, restricted to the scope. Also read the entry and write paths from step 1 directly: several patterns (shared meaning, scope, lifecycle) do not show up in grep.

Run searches from the scope root, or replace the trailing `.` with the scope paths. Exclude vendored, generated and minified code (`-g '!**/vendor/**' -g '!**/node_modules/**' -g '!*.min.js' -g '!**/dist/**'`). Some searches are deliberately broad (`.save()`, event listeners, `.get(key, default)`). If one returns more than about 50 hits, don't triage them all: rerun it on the entry and write paths from step 1, or intersect it with a second signal from the same pattern. Note what you narrowed in the report under "Not covered".

Record each candidate as `file:line`, pattern number and one line on why it matched. Search output is a candidate list, not a result.

### 3. Triage against "Safe when"
For each candidate, check the pattern's **Safe when** conditions in the actual code: unique constraints, transactions, the caller's guarantees, the type of the source data. Dismiss candidates that clearly meet them, with a few words on why. Keep the rest.

### 4. Verify
A finding needs a **concrete failing scenario**: a specific input, state or sequence of events, traced through the real code to a wrong outcome. Read the callers, the database constraints and the tests; don't infer behaviour from names.

Where it is cheap and safe, reproduce the failure with a test or a script against a test database. Never run anything against production data, and never change code during the audit unless the user asks.

Give each surviving candidate one verdict:
- **Confirmed:** traced end to end, or reproduced.
- **Question:** the code is coherent but correctness depends on a business rule you can't determine from the code (is a supplier allowed to change pack size? can two people approve the same order?). Write it as a question for the owners, not as a bug.
- **Dismissed:** the trace showed it is safe. Keep the reason.

Expect most candidates to end up dismissed. A short list of confirmed findings is the normal result.

### 5. Report
Order confirmed findings by impact. For each:

```
### <short title>  (P<N>, <pattern name>)
Location: path/to/file.py:123 (and siblings, if the same assumption appears elsewhere)
Assumption: <the unstated belief, one sentence>
Failing scenario: <input or sequence> -> <wrong outcome>
Evidence: <the trace through the code, or the reproduction and its output>
Impact: <who sees what, and whether it is silent>
Fix: <the local fix you'd ship now>. Durable: <the concept to make explicit, and the smallest mechanism that does it>.
```

Then:
- **Questions for the owners:** one line each, with the location and why the answer decides correctness.
- **Checked and safe:** counts per pattern, plus any dismissal worth knowing about (for example, "all `.first()` calls in matching are on unique keys").
- **Not covered:** patterns or areas you did not get to.

## Rules

- Report failures, not smells. A smell without a failing scenario goes in the dismissed count or becomes a question.
- Prefer the smallest change that makes the assumption explicit: a set of shared examples, a value that carries its unit, a result type that can say "ambiguous" or "unknown", a constraint, an idempotency key. Don't propose a framework or a rewrite.
- The local fix is often the right thing to ship first. Say so, and recommend the durable fix when the same assumption appears in more than one place.
- Look across languages and layers. The same business rule in Python, SQL and a frontend counts as one meaning implemented several times.
- Name siblings. When an assumption fails in one place, search for every other place that makes it.
