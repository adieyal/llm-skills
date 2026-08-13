---
last_updated: 2026-07-01
---

# Architecture Rules & Non-Negotiables

These rules are enforced as architecture lint. Violations are **ERROR** severity in audits.

## Canonical audit IDs

Canonical backend audit IDs are defined in:
- `skills/project-audit/rules/backend-rules.md`

This skill adds business-module-specific guidance using `BM-*` IDs.

---

## Architecture boundaries

- **ARCH-001**: `backend/modules/<name>/domain` imports stdlib only.
  No Django, no Pydantic, no pandas, no requests, no ORM types, no third-party libs.

- **ARCH-002**: Code under `backend/modules/` must never import from `backend/infrastructure/`.

- **BM-ARCH-001**: Application layer imports domain only.
  `backend/modules/<name>/application/*` must not import infrastructure or delivery frameworks.

- **BM-ARCH-002**: Modules must be business-only packages.
  No delivery technology imports (`django`, `rest_framework`, `drf_spectacular`) anywhere under `backend/modules/<name>/`.
  No `api/`, `interfaces/`, `admin/`, or `management/` inside module packages.

- **ARCH-003**: Cross-module imports must use public API only.
  External code, other modules, DI wiring, and infrastructure adapters must import from `backend/modules/<name>/__init__.py`, not from module internals.

- **BM-ARCH-003**: The facade is the only behavioral entrypoint.
  Use cases, domain services, entities, value objects, and policies are internal implementation details and must not be called directly from outside the module.

- **BM-ARCH-004**: Public support contracts are allowed.
  Ports, response DTOs, exceptions, and explicitly designated boundary types may be exported through `__init__.py` as supporting public contracts. These do not create alternate business entrypoints.

- **BM-ARCH-005**: Prefer application-owned boundary contracts over domain-internal types in public port signatures.
  Public ports should usually speak in primitives, response DTOs, and application-defined command/query records, not internal domain entities/value objects.

- **BM-ARCH-006**: Intra-module imports must be relative.
  Code inside `backend/modules/<name>/` must import sibling packages and files via relative imports such as `from .domain...` or `from ..ports...`, not absolute `backend.modules.<name>...` paths.
  Violations are **ERROR** severity in audits because absolute intra-module imports couple implementation files to the module's install path and weaken module portability.

## Dependency Injection

- **DI-001**: No manual instantiation of production adapters in module code.
  Production adapters are created in DI wiring/composition root.

- **BM-DI-001**: Module code receives dependencies via constructor injection.

- **BM-DI-002**: Module code must be testable with fake or in-memory port implementations.

## Port design

- **PORT-001**: Ports represent capabilities, not decisions.
  Ports must not use verbs such as `infer`, `choose`, `decide`, `recommend`, `detect`, `interpret`, or `validate`.

- **BM-PORT-001**: Public ports must not expose framework types.
  No Django models, ORM querysets, DataFrames, HTTP responses, request objects, Pydantic models, etc.

- **BM-PORT-002**: Public ports should be mechanically implementable.
  If the implementation requires business interpretation to satisfy the port, the logic is in the wrong layer.

## Exceptions

- **BM-EXC-001**: Domain/application raise module exceptions, not generic `Exception` or boundary-leaking framework errors.
  Parsing helpers may raise `ValueError` internally only if the facade or input mapper translates them into module exceptions.

- **EXC-001**: Adapters translate external exceptions (DB/HTTP/etc) into module exceptions at the boundary.

## Imports and structure

- **BM-PY-001**: No imports inside functions in production module code.
  Exception: lazy imports are allowed in DI provider functions to avoid import-time coupling.

- **BM-API-001**: `__init__.py` is the public contract surface.
  Anything not exported there is internal and cannot be used from outside the module.

## Delivery wrappers

- **BM-DELIVERY-001**: Reusable scripts and Django management commands that access business behavior must be thin wrappers around business modules.
  They may parse CLI/options, obtain dependencies through DI/composition, call the module facade, format output, and choose process exit codes.
  They must not own workflow policy, validation, ranking, readiness, publish logic, semantic interpretation, business-specific repair, or fallback behavior.

- **BM-DELIVERY-002**: Use the Django view thought experiment.
  If implementing the same behavior in a Django/DRF view would require duplicating logic from the script or command, the script or command is doing too much and the behavior belongs behind the module facade.
