# Module Structure & Public API

## What belongs where?

| Question | Put it in |
|---|---|
| Does it define business meaning, invariants, policy, or legal state transitions? | `domain/` |
| Does it orchestrate a business workflow, normalize external input, or coordinate ports? | `application/` |
| Does it talk to DB/APIs/files/ORM/network/frameworks? | `backend/infrastructure/` |
| Does it expose HTTP/DRF routes/serializers/schemas? | `backend/api/` |
| Is it the supported behavioral API for callers? | A facade class exported by the module `__init__.py` |
| Does it define a capability without implementation? | `application/ports.py` |
| Does it convert primitives/JSON-ish input into internal commands/queries/types? | `application/inputs.py` |
| Does it define internal or public boundary DTOs? | `application/dtos.py` |

## Required directory structure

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
````

`facade.py` is the default implementation layout. A module may use a
`facade/` package when it has multiple focused facade classes with distinct
caller groups or when one facade module has become materially difficult to
navigate:

```text
backend/modules/<module_name>/
├── __init__.py
└── facade/
    ├── __init__.py
    ├── <capability>.py
    └── <other_capability>.py
```

This does not create another public surface. External callers import facade
classes only from the module root, never from `.facade` or its children. Keep
related helpers private inside the facade package and do not use the package to
hide a single overloaded facade or business logic that belongs in
application/domain.

Technology-facing code lives outside the module:

```text
backend/infrastructure/<adapter_group>/
backend/api/<capability>/
```

## Forbidden inside `backend/modules/<module_name>/`

* `api/`
* `interfaces/`
* `admin/`
* `management/`
* ORM models
* serializer/schema modules
* delivery-framework code
* integration-client code

## Infrastructure naming rule

Name infra packages by what they integrate with, not by the module name.

Good:

* `backend/infrastructure/table_storage/`
* `backend/infrastructure/pos_api/`
* `backend/infrastructure/email_delivery/`

Avoid:

* `backend/infrastructure/table_manager/`

## Public API rules

The public API is small and stable. It exists in `backend/modules/<module_name>/__init__.py`.

### Behavioral entrypoint

* Export facade class(es).
* External callers use facade methods for business operations.

### Support contracts

Export these when needed:

* ports
* response DTOs returned by facade methods
* module exception hierarchy
* additional boundary types only if public port signatures require them

### Do not export

* use cases
* domain policies/services
* internal command/query DTOs
* parsing helpers
* private implementation details

### Important distinction

The facade is the only **behavioral** entrypoint.

Ports, exceptions, and response DTOs are **support contracts**. They may be public without becoming alternate execution paths into the module.

## Recommended `__init__.py` shape

```python
from .facade import ExampleModuleFacade
from .application.ports import ExampleRepoPort
from .application.dtos import ExampleResult
from .domain.exceptions import ExampleModuleError, ExampleConflictError

__all__ = [
    "ExampleModuleFacade",
    "ExampleRepoPort",
    "ExampleResult",
    "ExampleModuleError",
    "ExampleConflictError",
]
```
