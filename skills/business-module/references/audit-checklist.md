---
last_updated: 2026-04-27
---

# Business Module Audit Checklist

Use this checklist in Audit/Review Mode for backend business modules. It extends the implementation checklist with drift-specific checks for refactors, migrations, and PR reviews.

The canonical module model remains:

```text
backend/modules/<name>/
  domain/
  application/
  facade.py
  __init__.py

backend/infrastructure/
backend/api/
```

Do not apply a competing architecture while auditing. Extra folders such as `services/`, `queries/`, `projections/`, `facade_mixins/`, or compatibility namespaces must justify themselves inside the canonical model.

## Fast Audit Routine

1. Identify the package boundary and public import path.
2. Inspect `__init__.py`, `facade.py`, `domain/`, and `application/`.
3. Trace callers into the module and adapters out of the module.
4. List all public DTOs, ports, services, queries, and facade methods.
5. Find compatibility shims, deprecated folders, and old layer names.
6. Compare test placement with the boundary being tested.
7. Record findings as concrete file/symbol changes.

## Required Lenses

### 1. Layer Placement

- [ ] Business meaning and invariants live in `domain/`.
- [ ] Workflow orchestration lives in `application/`.
- [ ] Public behavior enters through `facade.py`.
- [ ] DB/API/queue/LLM/framework code lives in infrastructure or delivery, not the module.
- [ ] Optional `services/` or `queries/` folders are clearly application-layer constructs, not a second architecture.

Fail when a folder looks clean but contains logic owned by another layer.

### 2. Dependency Direction

- [ ] `domain/` imports stdlib only.
- [ ] `application/` does not import infrastructure or delivery code.
- [ ] `facade.py` does not construct production adapters.
- [ ] Infrastructure imports module ports/DTOs, not module internals unless explicitly part of the public contract.
- [ ] Runtime code does not import from deprecated or compatibility-only namespaces.

Treat directional import violations as hard architectural failures.

### 3. Type Contract Quality

- [ ] Public structured results use typed DTOs or value objects.
- [ ] Known shapes are not represented as `dict[str, object]`, `Any`, or nested raw mappings.
- [ ] DTOs are dumb boundary records and do not hide policy.
- [ ] Domain objects are not transport payloads in costume.
- [ ] Public ports avoid Django models, querysets, DataFrames, request/response objects, and Pydantic models unless the boundary explicitly requires that external type.

Escalate public raw-mapping contracts to high severity unless narrowly justified.

### 4. Wrapper Redundancy

- [ ] Every service/query/use-case class adds at least one of: validation, composition, policy, stronger typed contract, or caller boundary simplification.
- [ ] No class only forwards identical arguments to another class.
- [ ] No facade mixin exists only to move code sideways.
- [ ] No adapter wrapper exists only to rename another adapter.

Delete or inline pass-through wrappers unless they are temporary compatibility shims with an expiry plan.

### 5. Compatibility Debt

- [ ] Deprecated namespaces are quarantine only.
- [ ] Compatibility shims are small, documented, and shrinking.
- [ ] No new runtime code imports compatibility paths.
- [ ] Each shim has an owner or removal trigger.
- [ ] Old layer names stop being architecturally relevant after migration.

A refactor is not complete when the new layer exists. It is complete only when the old layer stops mattering.

### 6. Concept Duplication

- [ ] One concept has one canonical DTO/value object name and location.
- [ ] Similar names across layers are intentionally distinct.
- [ ] Enum/status vocabularies are preserved across boundaries.
- [ ] Public aliases do not create multiple equally valid import paths.
- [ ] Adapter DTOs do not drift from application DTOs silently.

Duplicate concept names are architecture issues, not cosmetic issues.

### 7. Public API And Export Hygiene

- [ ] `__init__.py` exports the facade and intentional support contracts only.
- [ ] Use cases, parsing helpers, private policies, and internal DTOs are not public.
- [ ] Public imports have one canonical path.
- [ ] The facade remains the only behavioral entrypoint.
- [ ] Public contracts are stable enough for API/task/adapter callers.

### 8. Boundary Discipline

- [ ] Adapters translate external records into module-facing types.
- [ ] Application logic does not inspect ORM rows, DataFrames, HTTP payloads, or framework exceptions.
- [ ] Exceptions are translated at the boundary.
- [ ] Status codes and enum values are preserved when crossing DTO/domain/infrastructure boundaries.
- [ ] Serialization behavior is explicit and tested at public boundaries.

### 9. Side-Effect Placement

- [ ] Importing a package does not eagerly construct heavy adapters or load framework runtime.
- [ ] LLM/DB/network clients are created in infrastructure composition, providers, or adapter methods as appropriate.
- [ ] Lazy imports are limited to composition roots or justified boundary shims.
- [ ] Module code remains easy to import in unit tests.

### 10. Testability

- [ ] Module tests use fake/in-memory ports and avoid real IO.
- [ ] Infrastructure tests cover adapter mapping, queries, exception translation, and serialization.
- [ ] API/task tests cover public response compatibility.
- [ ] Tests assert behavior and contracts, not only implementation wiring.
- [ ] Regression tests exist for compatibility and edge cases discovered during audit.

## Severity Guide

Use **high** severity for:
- forbidden dependency direction
- active logic in deprecated namespaces
- raw public contracts for known shapes
- duplicate canonical DTOs or statuses
- multiple public import paths for one concept
- pass-through public wrappers with no value
- compatibility shims used by runtime code

Use **medium** severity for:
- unclear layer placement with limited blast radius
- private raw mappings that are stable but poorly typed
- weak export hygiene that has not leaked to callers yet
- missing adapter-boundary tests for important mappings

Use **low** severity for:
- naming drift with no behavior impact
- minor folder organization confusion
- documentation or checklist mismatch

## Finding Format

For each finding, include:

```text
severity:
file + symbol:
violating rule:
why it matters structurally:
canonical replacement boundary/layer:
migration or cleanup plan:
scope: local | package-wide | transitional debt
```

## Scorecard

Score each category 0-2:

- layer placement
- dependency direction
- type contract quality
- wrapper redundancy
- compatibility debt
- concept vocabulary
- public API hygiene
- boundary discipline
- side-effect placement
- testability

Interpretation:

- 18-20: healthy
- 14-17: mostly healthy with cleanup needed
- 10-13: hybrid architecture, migration incomplete
- below 10: unstable module boundary

A package cannot be rated healthy while any high-severity issue remains.
