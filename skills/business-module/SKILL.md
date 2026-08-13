---
name: business-module
description: Use when designing, building, refactoring, or auditing backend bounded-context business modules with Clean Architecture, enforcing module boundaries, public contracts, thin delivery wrappers, dependency direction, and infrastructure separation.
last_updated: 2026-07-01
---

# Business Module

Use this skill when a backend capability should become, or remain, a real business module under `backend/modules/<name>/`.

This skill is the canonical source for both:
- **Design/Build Mode**: creating or refactoring a business module.
- **Audit/Review Mode**: reviewing a module for architectural drift, compatibility debt, weak contracts, or wrapper sprawl.

A business module is a bounded context with:
- a domain layer for business meaning, invariants, and policy
- an application layer for workflows, input shaping, ports, and update semantics
- a thin facade as the only behavioral entrypoint for callers

Infrastructure adapters are outside the module under `backend/infrastructure/`.
Delivery code is outside the module under `backend/api/`.

## Non-Negotiables

- Treat [architecture-rules.md](./references/architecture-rules.md) as the hard-rule source.
- Domain code is stdlib-only. No Django, DRF, pandas, requests, Pydantic, ORM types, or other third-party libraries.
- Module code must not import `backend/infrastructure/`.
- Imports within the same business module must be relative. Do not use absolute `backend.modules.<name>...` imports from one file inside the module to another file in that same module.
- Application code depends on domain only, never on infrastructure or delivery frameworks.
- Cross-module imports go through the target module's public API in `__init__.py`, never through internals.
- The facade is the only behavioral entrypoint. Public ports, DTOs, and exceptions may exist as support contracts.
- Reusable scripts and management commands that access business behavior are delivery wrappers. They must call the module facade and must not duplicate workflow policy, validation, ranking, readiness, publish logic, semantic interpretation, or business-specific repair.
- Ports describe mechanical capabilities, not business decisions. Avoid verbs like `decide`, `choose`, `infer`, `recommend`, `detect`, or `interpret`.
- Public ports must not expose framework types such as Django models, querysets, DataFrames, request/response objects, or Pydantic models.
- Module code receives dependencies by constructor injection. Production adapters are created in DI wiring, not inside the module.
- Domain and application raise module exceptions. Adapters translate external exceptions at the boundary.

## Placement Rules

Use [module-structure.md](./references/module-structure.md) and [layer-guide.md](./references/layer-guide.md) for the canonical layout.

Quick placement guide:

| If the code answers... | Put it in |
| --- | --- |
| What does this concept mean? What is legal? What must never happen? | `domain/` |
| What workflow runs, in what order, with which dependencies? | `application/` |
| How do we talk to DB, APIs, files, queues, or frameworks? | `backend/infrastructure/` |
| How is this exposed over HTTP or another delivery surface? | `backend/api/` |
| How is this exposed through a reusable script or management command? | Thin delivery wrapper that calls the module facade |
| What should external callers use? | Facade classes exported by `__init__.py` |

Canonical module shape:

```text
backend/modules/<module_name>/
├── __init__.py
├── facade.py
├── domain/
│   ├── __init__.py
│   ├── exceptions.py
│   ├── value_objects.py
│   ├── entities.py
│   └── policies.py
└── application/
    ├── __init__.py
    ├── dtos.py
    ├── inputs.py
    ├── ports.py
    └── use_cases/
        ├── __init__.py
        └── <use_case>.py
```

`facade.py` is the default. When a module has multiple focused facade classes
with distinct caller groups, or the facade implementation has become too large
to navigate safely, it may use an internal `facade/` package instead:

```text
backend/modules/<module_name>/
├── __init__.py
└── facade/
    ├── __init__.py
    ├── <capability>.py
    └── <other_capability>.py
```

The package is an implementation split, not a second public API. External
callers still import only from the module root. `facade/__init__.py` may compose
the facade classes for the module root to re-export, but callers must not import
from `facade` or its child modules directly. Do not introduce a facade package
merely to shorten a small file or distribute one incoherent facade across
mixins.

Forbidden inside the module:
- `api/`
- `interfaces/`
- `admin/`
- `management/`
- framework-bound models, serializers, schema helpers, or integration clients

## Sizing the Module

Use the module as one cohesive business capability that changes for the same reasons.

Split when:
- unrelated workflows are accumulating into service soup
- multiple aggregates or concepts rarely evolve together
- callers depend on distinct capabilities with different change patterns
- the module cannot state one crisp business responsibility

Merge or keep work inside an existing module when:
- the new code is only a thin wrapper around an adapter
- the split would only create file organization, not a new business boundary
- the candidate module cannot name meaningful invariants or owned vocabulary

## Design Sequence

### 1. Define the boundary

Clarify:
- what business problem the module owns
- what vocabulary it owns
- what invalid states or operations it must reject
- who the callers are and what the facade should expose

Use:
- [module-structure.md](./references/module-structure.md)
- [checklist.md](./references/checklist.md)

### 2. Design the domain first

Put real business meaning in `domain/`, not typed containers.

Domain owns:
- value objects
- entities and aggregates
- policies
- legal state transitions
- business invariants
- domain exceptions

Keep transport contracts, response shapes, and adapter payloads out of the domain.

Read:
- [domain.md](./references/domain.md)
- [layer-guide.md](./references/layer-guide.md)

### 3. Design the application layer

Application owns:
- use-case orchestration
- command/query DTOs
- input normalization and parsing
- explicit update semantics
- ports for required capabilities

Keep it out of service soup. DTOs are dumb boundary records. `inputs.py` may coerce and normalize, but must not become a hidden policy engine.

Whenever partial updates exist, model `unchanged`, `set`, `clear`, `inherit`, and `reset` explicitly instead of collapsing them with truthiness.

Read:
- [application.md](./references/application.md)
- [layer-guide.md](./references/layer-guide.md)

### 4. Define the public API

`__init__.py` is the public contract surface.

Export:
- facade class(es)
- ports needed by DI and infrastructure
- response DTOs when callers need them
- module exception hierarchy

Do not export:
- use cases
- parsing helpers
- internal command/query DTOs
- domain internals unless intentionally public

Important distinction:
- facade = only behavioral entrypoint
- ports/DTOs/exceptions = optional public support contracts

Read:
- [module-structure.md](./references/module-structure.md)
- [architecture-rules.md](./references/architecture-rules.md)

### 5. Keep infrastructure and DI outside the module

Adapters are mechanical translators. They implement ports, map external data into module-facing shapes, and translate external exceptions into module exceptions. They do not decide business policy.

DI wiring assembles adapters and facades in the composition root. Lazy imports are acceptable in provider functions only.

Read:
- [dependency-injection.md](./references/dependency-injection.md)

### 6. Keep scripts and commands thin

Reusable scripts and Django management commands are delivery adapters, just like HTTP views.

They may parse options, obtain the facade through DI/composition, call facade methods, format output, and translate module exceptions into messages or exit codes.

They must not own workflow policy, validation, filtering, ranking, readiness, publishability, semantic interpretation, enrichment, fallback, or repair.

Rule of thumb: if implementing the same behavior in a Django/DRF view would require duplicating logic from the script or command, the script or command is doing too much. Move the shared behavior into domain/application and expose it through the facade.

Read:
- [layer-guide.md](./references/layer-guide.md)
- [failure-patterns.md](./references/failure-patterns.md)

### 7. Test by boundary

Unit tests:
- cover domain and application logic
- use fake or in-memory ports only
- avoid real IO

Integration tests:
- cover concrete adapters against real systems or controlled environments
- validate mapping and exception translation

Do not mix unit and integration concerns in the same test.

Read:
- [testing.md](./references/testing.md)

## Audit/Review Mode

Use Audit/Review Mode when:
- reviewing a module-level refactor or PR
- checking a package after introducing `domain/`, `application/`, `ports`, `dtos`, `inputs`, `services`, `queries`, or compatibility shims
- deciding whether extra layers such as `services/`, `queries/`, `use_cases/`, `projections/`, or `facade_mixins/` should remain
- cleaning up drift after a migration

Audit with the same canonical business-module architecture. Do not switch to a competing layer model. If a package uses `queries/` or `services/`, judge whether those folders add validation, composition, policy, stronger typed contracts, or boundary simplification. If not, they are probably pass-through wrappers or transitional debt.

Always check:
- layer placement
- dependency direction
- type contract quality
- wrapper redundancy
- compatibility debt
- concept duplication
- public API/export hygiene
- boundary discipline
- side-effect placement
- testability
- reusable scripts and management commands are thin delivery wrappers around facades

Escalate to high severity when:
- a supposedly deprecated namespace still contains active logic
- a public service/query/facade support API returns raw `dict[str, object]`, `Any`, or nested raw dict/list payloads for known shapes
- a reusable script or management command duplicates workflow policy that an API view would also need
- two DTOs or value objects represent the same concept with unclear canonical ownership
- a package exposes multiple equally valid import paths for the same concept
- a class exists only as a forwarding alias with no validation, composition, policy, type-strengthening, or caller simplification
- runtime code imports from compatibility-only namespaces
- old layer names remain live after the new layer model is supposed to be canonical

For audit output, report each failed check with:
- severity
- file + symbol
- violating rule
- why it matters structurally
- canonical replacement boundary/layer
- migration or cleanup plan
- whether the problem is local, package-wide, or transitional debt

Read:
- [audit-checklist.md](./references/audit-checklist.md)
- [checklist.md](./references/checklist.md)
- [failure-patterns.md](./references/failure-patterns.md)

## Anti-Pattern Scan

Before finishing, scan [failure-patterns.md](./references/failure-patterns.md) for these common failures:

- infrastructure imports inside module code
- absolute intra-module imports such as `from backend.modules.<name>.application...` from inside the same module
- delivery/framework code under `backend/modules/...`
- smart adapters with business rules
- ports with decision verbs
- public ports exposing framework objects
- facade doing real business work
- manual adapter construction in module code
- domain full of DTO-like containers instead of business meaning
- `inputs.py` turning into a hidden policy engine
- truthiness-based partial updates
- external code calling use cases or domain internals directly
- reusable scripts or management commands duplicating business workflows instead of calling a facade
- cross-module imports that skip `__init__.py`
- examples that contradict the written rules

## Final Check

Use [checklist.md](./references/checklist.md) as the definition of done.

The module is not finished until you can answer all of these clearly:
- What business problem does it own?
- What vocabulary does it own?
- What invariants does it enforce?
- What workflows does the application layer coordinate?
- What support contracts are public?
- Could the module keep its identity if API, UI, or infrastructure changed?

## Reference Map

- [architecture-rules.md](./references/architecture-rules.md): hard rules and audit IDs
- [module-structure.md](./references/module-structure.md): canonical layout and public API rules
- [layer-guide.md](./references/layer-guide.md): per-layer responsibilities and examples
- [domain.md](./references/domain.md): domain design and audit guidance
- [application.md](./references/application.md): application design, workflow ownership, and update semantics
- [dependency-injection.md](./references/dependency-injection.md): DI and composition-root patterns
- [testing.md](./references/testing.md): unit vs integration testing rules
- [failure-patterns.md](./references/failure-patterns.md): anti-patterns and fixes
- [checklist.md](./references/checklist.md): final implementation and audit checklist
- [audit-checklist.md](./references/audit-checklist.md): architectural drift and module review checklist
- [table-manager.md](./references/table-manager.md): complete reference example
