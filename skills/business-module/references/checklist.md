---
last_updated: 2026-07-01
---

# Business Module Checklist (Definition of Done)

Use this as the final implementation and audit checklist for a business module.

## 1. Structure and boundaries

- [ ] `backend/modules/<name>/domain` uses stdlib-only imports (ARCH-001)
- [ ] `backend/modules/<name>/application` imports domain only and no infrastructure/delivery frameworks (BM-ARCH-001)
- [ ] Nothing under `backend/modules/<name>/` imports from `backend/infrastructure/` (ARCH-002)
- [ ] Nothing under `backend/modules/<name>/` imports delivery frameworks such as `django`, `rest_framework`, or `drf_spectacular` (BM-ARCH-002)
- [ ] The module package contains no delivery-facing folders such as `api/`, `interfaces/`, `admin/`, or `management/` (BM-ARCH-002)
- [ ] Imports inside `backend/modules/<name>/` use relative paths for same-module references rather than `backend.modules.<name>...` absolute imports (BM-ARCH-006)
- [ ] Cross-module imports use only the target module’s public API via `__init__.py` (ARCH-003)

## 2. Public API and entrypoints

- [ ] External code invokes business behavior through the facade only (BM-ARCH-003)
- [ ] External code does not call use cases directly
- [ ] External code does not instantiate domain entities, value objects, policies, or services directly
- [ ] `__init__.py` exports the facade class(es) (BM-API-010)
- [ ] `__init__.py` exports the ports required by infrastructure/DI as support contracts (BM-API-011)
- [ ] `__init__.py` exports facade response DTOs when callers need them (BM-API-012)
- [ ] `__init__.py` exports the module exception hierarchy (BM-API-013)
- [ ] `__init__.py` does not export use cases, parsing helpers, internal command/query DTOs, or domain internals unless a boundary type is explicitly intended to be public
- [ ] Public support contracts are not treated as alternate behavioral entrypoints
- [ ] Views, reusable scripts, and management commands can all reach the same behavior through the facade without duplicating business logic (BM-DELIVERY-001/002)

## 3. Facade

- [ ] Facade methods accept caller-friendly primitive inputs or simple collections (BM-FACADE-006)
- [ ] Facade constructs internal commands/queries inside the module
- [ ] Facade delegates to use cases rather than containing business rules (FACADE-001)
- [ ] Facade does not import infrastructure (ARCH-002)
- [ ] Facade does not import delivery frameworks or API-layer helpers (FACADE-005)
- [ ] Facade does not manually instantiate production adapters (DI-001)

## 4. Domain quality

- [ ] Domain contains business-owned concepts rather than just transport containers
- [ ] Important invariants are enforced in code, not only in comments
- [ ] Domain owns real behavior such as enforce/derive/compute/validate rather than serving as passive storage
- [ ] Important vocabularies are not left as unconstrained strings unless the variability is genuinely required
- [ ] `dict[str, Any]`, metadata bags, and `Any` are not used in the core of the domain unless there is a strong, explicit justification
- [ ] Domain exceptions represent business failure, not infrastructure failure (BM-EXC-001)
- [ ] Domain does not contain presentation shapes, transport contracts, or adapter payloads

## 5. Application quality

- [ ] `application/dtos.py` contains dumb boundary records rather than fake domain models
- [ ] `application/inputs.py` performs input normalization/parsing without becoming a policy engine
- [ ] Use cases are cohesive and workflow-oriented rather than one giant service blob
- [ ] Ports are `Protocol`s only (PORT-*)
- [ ] Ports describe mechanical capabilities, not decisions (PORT-001)
- [ ] Public ports do not expose framework types such as ORM models, DataFrames, HTTP objects, or Pydantic models (BM-PORT-001)
- [ ] Public ports are mechanically implementable; if business interpretation is required to satisfy the port, the logic is in the wrong layer (BM-PORT-002)
- [ ] Update semantics are explicit where partial updates exist; unchanged, set, clear, inherit, and reset are not collapsed via truthiness

## 6. Infrastructure and DI

- [ ] Concrete adapters live outside the module under `backend/infrastructure/<adapter_group>/`
- [ ] Adapters explicitly implement module ports
- [ ] Adapters translate external exceptions into module exceptions at the boundary (EXC-001)
- [ ] Adapters do not contain business rules
- [ ] Production adapters are created in DI wiring, not in module code (DI-001)
- [ ] Dependencies are injected via constructors (BM-DI-001)
- [ ] The module can be tested with fake or in-memory port implementations (BM-DI-002)

## 7. Tests

- [ ] Unit tests cover new domain and application logic without real IO (TEST-001)
- [ ] Unit tests use fake/in-memory ports only
- [ ] Integration tests cover real adapters against real systems (BM-TEST-002)
- [ ] Unit and integration concerns are not mixed in the same test (BM-TEST-003)

## 8. Delivery wrappers

- [ ] Reusable scripts and management commands contain only delivery mechanics: option parsing, DI/facade calls, output formatting, and exit-code translation
- [ ] Reusable scripts and management commands do not reconstruct workflows that belong in use cases
- [ ] Reusable scripts and management commands do not duplicate validation, filtering, ranking, readiness, publish logic, semantic interpretation, enrichment, fallback, or repair that a Django view would also need
- [ ] Reusable scripts and management commands import the module public API/facade rather than module internals

## 9. Quick failure scan

- [ ] No `backend/modules/*` imports from `backend/infrastructure/*`
- [ ] No ports with verbs like `decide`, `choose`, `infer`, `recommend`, or `detect`
- [ ] No public port signatures returning or accepting framework objects
- [ ] No facade methods implementing business policy directly
- [ ] No manual adapter construction in module code
- [ ] No domain imports of Django/Pydantic/pandas/requests/ORM types
- [ ] No absolute same-module imports like `from backend.modules.<name>...` from inside the module itself
- [ ] No cross-module internal imports
- [ ] No leaking ORM/HTTP/network exceptions past adapter boundaries
- [ ] No external code calling use cases/domain logic directly
- [ ] No reusable script or management command duplicates business workflows instead of calling a facade
- [ ] No examples or docs inside the skill that contradict the rules

## 10. Final semantic check

A module is only done if these questions have clear answers:

- [ ] What business problem does this module own?
- [ ] What vocabulary does it own?
- [ ] What invariants does it enforce?
- [ ] What workflows does the application layer coordinate?
- [ ] What invalid states or operations does it explicitly refuse?
- [ ] Could the module keep its identity if API, UI, or infrastructure changed?

If any of those are fuzzy, the module is not yet finished.
