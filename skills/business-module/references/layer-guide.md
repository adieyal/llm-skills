# Layer Implementation Guide

## Domain layer

Domain exists to encode business meaning.

It owns:
- invariants
- legal states and transitions
- business vocabulary
- pure policies
- domain exceptions

### Value objects

- Use `@dataclass(frozen=True)`
- Validate in `__post_init__`
- Raise module exceptions, not `ValueError`, at the public domain boundary

```python
from dataclasses import dataclass
from .exceptions import InvalidCustomerEmail

@dataclass(frozen=True)
class CustomerEmail:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().lower()
        if "@" not in normalized:
            raise InvalidCustomerEmail(self.value)
        object.__setattr__(self, "value", normalized)
````

### Entities / aggregates

* Enforce invariants in constructors/methods
* Keep storage/framework concerns out
* Prefer explicit behavioral methods over passive structs

### Domain policies

Use `domain/policies.py` for pure, reusable business rules that do not belong naturally on one entity.

---

## Application layer

Application coordinates business work. It is not infrastructure and not presentation.

It owns:

* use-case orchestration
* command/query records
* public or internal boundary DTOs
* input normalization/parsing
* coordination across ports
* explicit update semantics

It does **not** own:

* ORM/HTTP/framework mechanics
* rendering/UI shapes
* raw adapter payloads
* core business meaning better expressed in domain

### DTOs (`application/dtos.py`)

Use DTOs for boundary data between facade/use cases/ports.

Rules:

* dumb data containers
* no framework imports
* no business invariants beyond basic shape sanity
* prefer frozen dataclasses

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class CustomerSummary:
    customer_id: str
    email: str
    is_active: bool
```

### Inputs (`application/inputs.py`)

Use for converting raw external values into internal commands, enums, and normalized representations.

Rules:

* facade invokes these helpers
* they may do parsing, normalization, alias resolution, strict coercion
* they must not become a second domain layer
* they must not import frameworks

Good verbs:

* `parse_*`
* `normalize_*`
* `coerce_*`
* `build_*_command`

### Use cases (`application/use_cases/`)

Use cases orchestrate workflows and transactions.

Rules:

* small, cohesive, and intention-revealing
* depend on ports and domain only
* no framework imports
* no rendering logic
* no transport concerns
* no generic “service soup”

Good use case responsibilities:

* load state through ports
* invoke domain policies/entities
* apply update semantics
* persist via ports
* return response DTOs

Bad use case responsibilities:

* serialize HTTP responses
* decide UI widget layout
* call raw ORM objects directly
* contain regex-heavy transport parsing that belongs in input mapping
* act as a dumping ground for unrelated workflows

### Ports (`application/ports.py`)

Ports describe mechanical capabilities required by application logic.

Rules:

* `Protocol` only
* mechanically implementable
* no policy verbs
* no framework types
* prefer primitives or boundary DTOs over internal domain types in public signatures

Good port:

```python
from typing import Protocol
from .dtos import CustomerSummary

class CustomerReaderPort(Protocol):
    def get_summary(self, customer_id: str) -> CustomerSummary | None: ...
```

Bad port:

```python
class CustomerPort(Protocol):
    def decide_discount(self, customer_id: str) -> float: ...
```

---

## Facade rules

Facade is thin and public.

It:

* accepts primitive caller-friendly inputs
* builds commands/queries via `application/inputs.py`
* delegates to use cases
* returns response DTOs
* translates input errors into stable module exceptions where needed

It does not:

* contain business rules
* instantiate production adapters
* import infrastructure
* import delivery frameworks

Pattern:

```python
from .application.inputs import build_create_customer_command
from .application.use_cases.create_customer import CreateCustomerUseCase

class CustomerModule:
    def __init__(self, repo):
        self._create_customer = CreateCustomerUseCase(repo=repo)

    def create_customer(self, *, email: str) -> None:
        command = build_create_customer_command(email=email)
        self._create_customer.execute(command)
```

---

## Infrastructure adapter rules

Adapters are mechanical translators between ports and external systems.

They:

* explicitly implement ports
* translate external exceptions into module exceptions
* map external representations into DTOs/primitives
* do not own business rules

Avoid returning framework objects across the port boundary.

---

## Delivery wrapper rules

Reusable scripts and Django management commands are delivery adapters. They should be as replaceable as an HTTP view.

They may:

* parse command-line arguments or management-command options
* load configuration needed to select the correct DI/composition root
* obtain the module facade from DI or an approved factory
* call one facade method or a small sequence of facade methods
* format module outputs for humans or machines
* translate module exceptions into stderr messages and exit codes

They must not:

* decide business policy, readiness, publishability, eligibility, ranking, or semantic meaning
* reconstruct a workflow that should be a use case
* import module internals instead of the package-root public API/facade
* duplicate validation, normalization, filtering, grouping, or enrichment that a Django view would also need
* repair module output with fallback, compatibility, or special-case logic

Rule of thumb:

> Could I implement the same behavior in a Django/DRF view by calling the same facade method and changing only request/response formatting?

If yes, the command/script is probably thin enough. If no, move the shared behavior into the module's domain/application layer and expose it through the facade before wiring the command/script.

---

## Quick reference: allowed verbs by layer

| Layer                 | Allowed verbs                                                |
| --------------------- | ------------------------------------------------------------ |
| Domain                | validate, enforce, derive, compute, check, reconcile         |
| Application use cases | create, update, delete, process, calculate, compile, resolve |
| Inputs                | parse, normalize, coerce, build                              |
| Ports                 | get, list, fetch, save, store, delete, execute               |
| Adapters              | translate, map, persist, call, serialize                     |
| Facade                | same business verb as the use case it delegates to           |
| Wrappers              | parse options, invoke, format, print, exit                   |

If the verb does not fit the layer, the code is probably in the wrong place.
