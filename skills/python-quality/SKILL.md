---
name: python-quality
description: Review Python code quality against strict standards (imports, typing, precise contracts, exceptions, architecture, and tests), and produce actionable file:line findings with concrete fixes.
last_updated: 2026-07-22
metadata:
  short-description: Python quality review rubric
---

# Python Quality

Use this skill when the user asks for a Python code quality review, strict lint-style critique, or an audit of changed Python files.

This is a quality audit rubric, not a formatter checklist. Automated tools find many issues, but the manual pass must look for boundary bugs, type drift, hidden side effects, and tests that appear green while missing behavior.

## Inputs

- Optional scope argument: file paths and/or directories.
- If no scope is provided, review recently changed Python files from git diff.
- If the user asks for findings only, do not edit files.
- If the user asks to fix, apply minimal safe edits, fix all in-scope type errors, and re-run relevant checks.

## Workflow

1. Resolve scope.
2. Identify public entrypoints and boundaries first:
   - API views / CLI commands / task handlers
   - use cases / services / domain functions
   - adapters for DB, network, filesystem, queues, LLMs, time, randomness
   - serialization/deserialization boundaries
3. Run automated checks where available:
   - `uv run ruff check <scope>`
   - `uv run ruff format --check <scope>`
   - type checker, if configured
   - targeted tests for touched areas
   If fixing code, type checker errors inside the requested scope are part of the work, not optional follow-up. Resolve them before finalizing unless they are out of scope, caused by unrelated pre-existing files, or blocked by missing configuration; report any such exception explicitly.
4. Perform the manual audit using the phased checklist below.
5. Report findings ordered by severity, with exact `file:line`.
6. Include commands run, outcomes, and residual verification gaps.

## Phased Checklist

Use this order during review. It reduces the chance of getting trapped in local style comments before checking production correctness.

### Phase 1: Import And Package Hygiene

- Imports should be at module top unless an inline import has a clear reason: circular dependency, optional dependency, expensive framework bootstrap, or delayed plugin loading.
- Package `__init__.py` files should not eagerly load DI containers, framework settings, DB models, network clients, task queues, or expensive factories unless the package is explicitly a bootstrap module.
- Avoid circular imports and import-time side effects.
- Public re-exports must be deliberate. Prefer importing objects from their canonical owner module; if re-exporting, list it explicitly in `__all__`.
- Do not let infrastructure/helper modules become accidental public owners of domain or API response objects.

### Phase 2: Boundary Contracts And Type Coercion

- Public functions, adapters, task handlers, and API entrypoints need explicit parameter and return types.
- Prefer typed arguments and return values over untyped ones; avoid omitting annotations on public or boundary-facing callables.
- Avoid weak types wherever a stronger contract is practical. `Any`, `object`, untyped `dict`, untyped `list`, and broad containers such as `dict[str, object]`, `Mapping[str, Any]`, or `list[object]` are undesirable by default, especially in public APIs, DTOs, ports, application services, adapters, and tests that define expected shapes.
- Flag unnecessary `Any` and `object` in parameters, return types, attributes, DTO fields, mocks/fakes, and nested container values. Prefer a precise domain type, `Protocol`, generic `TypeVar`, `TypedDict`, dataclass/Pydantic model, or explicit union of known variants.
- Treat `Any` and `object` as temporary escape hatches that require justification. They are acceptable only when the value is genuinely opaque at that boundary, is validated/narrowed immediately, is intentionally generic with a typed protocol/generic wrapper, or is required by an external library contract. The code should narrow to a precise type before business logic branches on it.
- Do not use weak container types for known payloads. Prefer dataclasses, Pydantic models, `TypedDict`, `Protocol`, `Mapping[str, PreciseType]`, `Sequence[PreciseType]`, or a small value object, depending on ownership and mutability.
- Avoid stringly typed arguments and return values when the valid values are a closed set. Prefer `Enum` for domain concepts that cross module or runtime boundaries, and `Literal[...]` for small local APIs or structural payload fields. Use raw `str` for open-ended prose, identifiers, user text, and genuinely unbounded external values.
- Return precise closed-set types too. A function that accepts or computes a domain state, mode, category, strategy, status, or result kind should return the matching `Enum`/`Literal[...]`/DTO field type instead of plain `str`, even when the current implementation happens to serialize to strings later.
- Avoid broad unions such as `str | None`, `Enum | str`, or `object` when the domain has a closed state model. Parse external input once at the boundary into the enum/literal/domain type, then keep the precise type internally.
- Request/query/task/env inputs must be parsed and coerced into the declared DTO types before entering application code.
- Check for split strings, JSON mappings, env vars, CLI args, and queue payloads producing `str` where code expects `int`, `float`, `bool`, enum, date, or structured DTO.
- Dynamic attribute access (`getattr`, `setattr`, `hasattr`, `delattr`) should be rare and justified. Prefer explicit attributes for type safety.
- Preserve enum values across DTO/domain/infrastructure boundaries; do not accidentally serialize enum reprs such as `Unit.GRAM` when callers expect `"gr"`.

### Phase 3: Data Model Ownership And Mutability

- Prefer dataclasses, Pydantic models, or explicit domain types for structured data.
- `TypedDict` is acceptable mainly for external JSON contracts or incremental migration.
- Check mutability assumptions: if a dataclass/model/domain value object is frozen or intended immutable, helpers must return copied/rebuilt objects, not mutate fields.
- Do not mutate shared DTOs cached in maps/lists unless mutation is part of the type contract.
- Avoid silent data corruption from aliasing one object instance under several keys and then mutating it for one caller.
- Keep domain/public response objects out of infrastructure-local type modules unless the ownership boundary explicitly says otherwise.

### Phase 4: Error Handling And Status Semantics

- No bare `except:`.
- Avoid broad `except Exception:` except at explicit boundary adapters where exceptions are translated, logged, and returned or re-raised intentionally.
- If a workflow promises a result/status object, the exception boundary should cover the full workflow, not only the final dependency call.
- Do not silently swallow errors with `pass`, log-only handling, or default values unless the fallback is documented and safe.
- Prefer fail-fast for invalid internal state; use boundary validation for external input.
- Do not replace precise domain errors with generic statuses unless the public contract requires it.

### Phase 5: Selection, Ordering, And Edge Cases

- Review cumulative thresholds, top-N selection, pagination, batching, chunking, and retries for off-by-one behavior.
- Check these edge cases explicitly:
  - empty input
  - one item
  - all items filtered out
  - first item exceeds a threshold
  - the item that crosses a threshold
  - duplicate sort keys
  - duplicate IDs/names
- Make ordering deterministic when results are user-visible, cached, snapshotted, or fed to an LLM.
- Avoid relying on set/dict iteration order when the input order is semantically meaningful.
- For retries and batching, verify that partial failures do not drop items, duplicate work incorrectly, or change result ordering unexpectedly.

### Phase 6: Simplicity, Architecture, And Modularity

- Avoid overly clever constructs that reduce clarity: `exec`, `eval`, complex walrus usage, dense nested comprehensions, implicit metaprogramming.
- If a string or number comes from a stable closed list, prefer `Enum` or `Literal` over raw strings or loose scalar types. Patterns like `MyEnum | str | None` are a code smell; only allow them in very rare cases where explicit introspection is genuinely required.
- Flag functions that accept, return, or branch on magic strings, magic numbers, or weakly typed status/mode/category fields when those values are a closed set. The fix is usually a boundary parser plus an internal enum/literal contract, with serialization kept at the outer boundary.
- Use enums or strongly typed constants for control-flow states.
- `assert` outside tests is a violation; replace with explicit exceptions.
- Prefer composition and Protocol/ports over deep inheritance, hidden mixins, and `super()` chains for service boundaries.
- Flag functions/classes/modules doing multiple unrelated jobs.
- Prefer domain/feature grouping over generic `utils`/`helpers` sprawl.
- Infrastructure components should depend on interfaces/ports where possible, not concrete sibling adapters.

Examples:

- Good: `def handle(status: Literal["open", "closed"]) -> None: ...`
- Good: `class Mode(Enum): FAST = "fast"; SAFE = "safe"`
- Good: `def load(mode: Mode) -> None: ...`
- Good: `def resolve_mode(raw: str) -> Mode: ...`
- Good: `def status_for(job: Job) -> Literal["queued", "done", "failed"]: ...`
- Good: `class Payload(TypedDict): status: Literal["queued", "done"]; count: int`
- Bad: `def handle(status: str | None) -> None: ...` when the values are a fixed closed set
- Bad: `def status_for(job: Job) -> str: ...` when callers branch on fixed status values
- Bad: `def save(payload: dict[str, object]) -> None: ...` when the payload shape is known
- Bad: `def route(mode: str) -> None: ...` followed by `if mode == "fast": ...`
- Bad: `def parse(value: MyEnum | str | None) -> object: ...` unless the code is intentionally introspecting mixed runtime forms

### Phase 7: Test Quality And Proof

- Tests should verify observable behavior, not logs or internal call choreography, unless call ordering is the behavior.
- Prefer dependency injection and fakes over broad patching where practical.
- For each audit finding, prefer one failing test per behavior. Avoid one broad test that aborts on the first failure and hides the rest.
- Add tests at the boundary where the bug is observable:
  - parsing/coercion bugs at API/task/CLI boundaries
  - status/exception bugs at use-case or public workflow boundaries
  - adapter query bugs at adapter tests
  - selection/order bugs at pure policy/function tests
- Tests should cover edge cases from Phase 5 when that logic is touched.
- Avoid tests that only assert implementation details while missing the behavior users rely on.

## Severity Guide

Use the highest applicable severity.

1. `Critical`: likely data loss, security issue, silent corruption of durable data, or public contract break with broad blast radius.
2. `High`: likely production regression, wrong results/statuses, exception leak across a public boundary, nondeterministic user-visible behavior, or dangerous type drift.
3. `Medium`: maintainability or quality issue with clear failure mode, narrow blast radius, or strong chance of future bugs.
4. `Low`: style, consistency, readability, or organization issue that does not currently threaten behavior.

## Output Contract

### Findings First

List findings by severity. For each finding include:

- severity
- category tag
- file reference with line
- what is wrong
- why it matters
- concrete failure example when possible
- recommended fix
- test that should be added or updated

Recommended compact format:

```text
1. High [Boundary Contracts] @ path/to/file.py:42
   What: ...
   Why: ...
   Example: ...
   Fix: ...
   Test: ...
```

### Then Summary

- Files reviewed
- Commands run and outcomes
- Areas checked with no issue found, if meaningful
- Residual risks/gaps, for example no type checker configured or no integration path exercised
- Type checker status, including confirmation that all in-scope type errors were fixed or a concrete explanation for any remaining errors

If no issues are found, explicitly state:

- “No quality violations found under this rubric.”
- Remaining risk or verification gaps.
