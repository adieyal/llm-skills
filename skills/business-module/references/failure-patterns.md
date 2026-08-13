---
last_updated: 2026-07-01
---

# Failure Patterns (Anti-Patterns + Fixes)

These are common ways clean-architecture business modules decay. Treat them as lint rules for humans and LLMs.

---

## 1) Infrastructure leaks into the module

### Symptom

Application or domain imports anything from `backend/infrastructure/`.

```python
from backend.infrastructure.customer_storage.adapters import DjangoCustomerRepo  # ❌
````

### Why it is bad

The dependency rule is inverted. The module becomes infrastructure-aware, harder to test, and harder to refactor.

### Fix

Define a port in `application/ports.py` and inject an adapter through DI.

---

## 2) Delivery framework code appears inside the module

### Symptom

Module code imports Django, DRF, serializers, request objects, schema helpers, or view logic.

```python
from rest_framework.request import Request  # ❌
```

### Why it is bad

The module boundary collapses. Business logic becomes coupled to transport and delivery concerns.

### Fix

Keep delivery code under `backend/api/...`. The module should not know or care how it is invoked.

---

## 3) “Smart” adapters contain business rules

### Symptom

An adapter computes totals, decides status, validates business legality, or applies policy.

```python
class PostgresOrderRepo(OrderRepoPort):
    def save(self, order: Order) -> None:
        order.total = order.qty * order.unit_price  # ❌ business logic
```

### Why it is bad

Adapters should translate between the module and external systems. They should not change business meaning.

### Fix

Move computations and rules into domain/application before calling the adapter.

---

## 4) Ports encode decisions instead of capabilities

### Symptom

A port answers what should happen instead of exposing a mechanical action.

```python
class PricingPort(Protocol):
    def choose_discount(self, customer_id: str) -> float: ...  # ❌
```

### Why it is bad

You have outsourced business reasoning to whatever implements the port.

### Fix

Ports should expose capabilities such as fetch/get/list/save/store. Domain/application should own the decision logic.

---

## 5) Ports expose framework types

### Symptom

A port returns or accepts DataFrames, Django models, ORM querysets, HTTP objects, or Pydantic schemas.

```python
class SalesPort(Protocol):
    def get_sales(self) -> pd.DataFrame: ...  # ❌
```

### Why it is bad

The boundary is no longer stable or framework-agnostic. The module becomes welded to infrastructure representation choices.

### Fix

Use primitives, application DTOs, and explicitly public boundary records.

---

## 6) Facade becomes a god object

### Symptom

The facade starts containing actual business rules “because it is the public API”.

```python
class CustomerModule:
    def create_customer(self, email: str) -> None:
        if email.endswith("@blocked.com"):  # ❌ domain policy in facade
            ...
```

### Why it is bad

The facade becomes glue plus policy plus orchestration. The application/domain layers become decorative.

### Fix

Facade shapes input, calls use cases, and returns outputs. Business rules live in domain/application.

---

## 7) Manual adapter instantiation in module code

### Symptom

Use cases or facades instantiate repositories, clients, or adapters directly.

```python
class CreateInvoiceUseCase:
    def __init__(self):
        self._repo = DjangoInvoiceRepo()  # ❌
```

### Why it is bad

Hidden dependencies, hard-coded production wiring, poor testability.

### Fix

Inject dependencies via constructor. Create adapters in DI only.

---

## 8) Domain depends on frameworks or representation libraries

### Symptom

Domain imports Django, pandas, Pydantic, requests, ORM types, or transport-layer types.

```python
@dataclass(frozen=True)
class CustomerSnapshot:
    model: CustomerModel  # ❌
```

### Why it is bad

Meaning becomes coupled to plumbing.

### Fix

Keep domain in stdlib-only types and module-owned concepts.

---

## 9) Typed containers are mistaken for domain models

### Symptom

The `domain/` folder is mostly schemas, aliases, and plain records with little or no business behavior.

### Why it is bad

The module looks structured but has no real semantic center. The hardest business logic ends up elsewhere.

### Fix

Move transport and boundary records to application. Put actual invariants, policies, transitions, and business-owned behavior in domain.

---

## 10) DTOs enforce domain rules

### Symptom

Application DTOs start validating real business invariants.

```python
@dataclass(frozen=True)
class CreateUserCommand:
    email: str

    def __post_init__(self):
        if email_is_blacklisted(self.email):  # ❌ business rule
            ...
```

### Why it is bad

The boundary between application records and domain meaning becomes blurred.

### Fix

DTOs are dumb containers. Domain/application use cases enforce business rules via domain concepts and policies.

---

## 11) External code calls use cases or domain logic directly

### Symptom

Views, jobs, CLI commands, DI wiring, or other modules instantiate use cases or domain services directly.

```python
from backend.modules.customer.application.use_cases.create_customer import CreateCustomerUseCase  # ❌
```

### Why it is bad

You now have multiple uncontrolled entrypoints and caller coupling to internals.

### Fix

External code imports the facade from the module’s public API and calls facade methods only.

---

## 12) Cross-module imports skip public API

### Symptom

One module imports another module’s internal files.

```python
from backend.modules.customer.domain.value_objects import CustomerId  # ❌
```

### Why it is bad

This couples callers to internal structure and makes internal refactors dangerous.

### Fix

Import only from `backend.modules.customer`.

If a type is truly needed externally, export it intentionally through `__init__.py`. Otherwise it is internal.

---

## 13) Reusable scripts or management commands duplicate business workflows

### Symptom

A reusable script or Django management command parses options and then performs validation, filtering, ranking, readiness checks, publish decisions, semantic interpretation, enrichment, fallback, or repair itself.

```python
class Command(BaseCommand):
    def handle(self, *args, **options):
        if options["mode"] == "publish" and is_ready(row):  # ❌ business workflow in command
            ...
```

### Why it is bad

The command becomes a second owner of business behavior. If the same behavior is needed in a Django/DRF view, the logic must be copied or reinterpreted, creating split brain.

### Fix

Move the shared workflow into domain/application, expose it through the facade, and leave the command as a thin wrapper: parse options, obtain the facade, call it, format output, and translate exceptions into process status.

---

## 14) Public API rules are contradicted by examples

### Symptom

The written rules say one thing, but the reference example demonstrates another.

Examples:

* rules forbid framework types in ports, example uses DataFrame in ports
* rules say domain raises module exceptions, example raises `ValueError`
* rules say cross-module imports use `__init__.py`, example imports internals

### Why it is bad

LLMs follow examples more literally than prose. Contradictory examples will produce broken output.

### Fix

Treat reference examples as executable policy. If the example violates the rules, replace the example.

---

## 15) Same-module imports use absolute module paths

### Symptom

Code inside a business module imports another file from that same module through `backend.modules.<name>...`.

```python
from backend.modules.customer.application.ports import CustomerRepoPort  # ❌
```

### Why it is bad

Business modules should stay decoupled from the application's global package layout. Relative imports keep intra-module references local to the module boundary and make moves, extraction, and isolated testing safer.

### Fix

Use relative imports for anything inside the same module.

```python
from ..ports import CustomerRepoPort  # ✅
```

Treat this as **BM-ARCH-006** and fail audits at **ERROR** severity.

---

## 16) Application layer turns into service soup

### Symptom

A single `use_cases.py` or “service” class contains unrelated workflows, helper methods, parsing logic, and orchestration blobs.

### Why it is bad

Cohesion disappears, responsibilities blur, and the application layer becomes a dumping ground.

### Fix

Split by workflow and intent:

* commands
* queries
* orchestrators

Each use case should correspond to one clear business transaction or query.

---

## 17) `inputs.py` becomes a hidden policy engine

### Symptom

Input normalization starts choosing business outcomes or applying core policy.

### Why it is bad

The application boundary becomes opaque. Real logic is hidden in parsing code.

### Fix

Use `inputs.py` for coercion, normalization, alias handling, and command/query construction only. Put business policy in domain or use cases.

---

## 18) Truthiness-based update semantics

### Symptom

Partial updates rely on `None`, empty collections, or truthiness to mean several different things.

```python
filters = new_filters or existing_filters  # ❌
```

### Why it is bad

You collapse:

* unchanged
* set
* clear
* inherit
* reset

These are not the same operation.

### Fix

Model update semantics explicitly.

---

## 19) Domain exceptions describe infrastructure failure

### Symptom

`domain/exceptions.py` contains errors like:

* HTTP timeout
* database unavailable
* serializer error
* connector auth failure

### Why it is bad

Those are dependency failures, not business failures.

### Fix

Keep business failure in domain/application exception hierarchy. Translate infrastructure failures at adapter boundaries.

---

## 20) Shared “utils” becomes a shadow module

### Symptom

A `shared/`, `common/`, or `utils/` package accumulates project-specific business logic used by multiple modules.

### Why it is bad

Ownership disappears and refactoring becomes impossible because the code is “shared” but not actually generic.

### Fix

Either:

* create a real module with owned concepts and a public API
* keep it as purely mechanical helper code with zero business meaning
* move it back into the module that owns the behavior

---

## 21) Facade-only is interpreted too literally

### Symptom

The rule “facade is the only entrypoint” is interpreted as “nothing else can be exported publicly”.

### Why it is bad

Infrastructure and DI still need stable public support contracts such as ports, DTOs, and exceptions.

### Fix

Be precise:

* facade is the only **behavioral** entrypoint
* ports/DTOs/exceptions may be public **support contracts**
* support contracts are not alternate business entrypoints

---

## 22) Domain types are leaked unnecessarily in public port signatures

### Symptom

Ports expose internal domain entities/value objects even when primitives or application DTOs would do.

### Why it is bad

You widen the public surface area and make domain internals harder to change.

### Fix

Prefer primitives and application-owned boundary records in public port signatures. Only expose domain types when there is a strong reason.

---

## 23) Unit and integration concerns are mixed

### Symptom

A “unit” test hits a real DB or external API, or an “integration” test mocks half the system.

### Why it is bad

The test no longer tells you what failed.

### Fix

* Unit tests: domain/application + fake ports
* Integration tests: real adapters + real systems
* No hybrids

---

## Stop-doing-this audit scan

If you see any of these, stop and refactor:

* `from backend.infrastructure...` inside a module
* framework imports under `backend/modules/...`
* ports with `decide/choose/infer/recommend/detect`
* public ports using DataFrame/ORM/Pydantic/HTTP objects
* facade implementing business rules
* external code importing `application.use_cases` or `domain.*`
* examples contradicting written rules
* truthiness-based partial updates
* domain exceptions describing transport or adapter failure
* `shared/utils` holding business logic with no owner

---

## Allowed verbs by layer

| Layer     | Allowed verbs                                                |
| --------- | ------------------------------------------------------------ |
| Domain    | validate, enforce, derive, compute, reconcile, check         |
| Use cases | create, update, delete, process, calculate, compile, resolve |
| Inputs    | parse, normalize, coerce, build                              |
| Ports     | get, list, fetch, save, store, delete, execute               |
| Adapters  | translate, map, persist, call, serialize                     |
| Facade    | same business verb as the use case it delegates to           |

If the verb does not fit the layer, the code is probably in the wrong place.
