# Dependency Injection with python-injector

Use DI to assemble production adapters and facades. Keep it simple.

## Preferred composition rule

For most modules, use this pattern:

- adapters are instantiated in DI
- facade is instantiated in DI
- facade constructs thin/stateless use cases internally
- module code never instantiates production adapters

This keeps the composition root small and avoids over-engineering.

## DI entry points

```text
cli/container.py
backend/infrastructure/di.py
````

Use whichever composition root is appropriate for the runtime environment.

## Provider rules

1. Use `@singleton` for stateful or expensive adapters:

   * repositories
   * API clients
   * connection pools
   * caches

2. Facades may be singleton if they are stateless wrappers over injected dependencies.

3. Use cases usually do not need direct DI providers if the facade constructs them internally.

4. Lazy imports inside provider functions are allowed to avoid import-time coupling.

5. Use `TYPE_CHECKING` for type-only imports where helpful.

## Example

```python
from __future__ import annotations

from typing import TYPE_CHECKING
from injector import Injector, Module, provider, singleton

if TYPE_CHECKING:
    from backend.modules.customer import CustomerModule, CustomerRepoPort

class CustomerDIModule(Module):
    @provider
    @singleton
    def provide_customer_repo(self) -> "CustomerRepoPort":
        from backend.infrastructure.customer_storage.factory import create_customer_repo
        return create_customer_repo()

    @provider
    @singleton
    def provide_customer_module(
        self,
        repo: "CustomerRepoPort",
    ) -> "CustomerModule":
        from backend.modules.customer import CustomerModule
        return CustomerModule(repo=repo)

def create_container() -> Injector:
    return Injector([CustomerDIModule()])
```

## What not to do

Wrong:

```python
class CustomerUseCase:
    def __init__(self):
        self._repo = DjangoCustomerRepo()
```

Wrong:

```python
class CustomerModule:
    def __init__(self):
        self._repo = DjangoCustomerRepo()
```

Right:

```python
class CustomerModule:
    def __init__(self, repo: CustomerRepoPort):
        self._repo = repo
```

## Testing

Use DI for integration-style composition tests if useful, but unit tests should usually instantiate the facade/use case directly with fake ports.

```python
class FakeCustomerRepo(CustomerRepoPort):
    ...
```

## Heuristic

If adding a DI provider does not reduce coupling or complexity, do not add it.

Prefer the simplest composition that:

* keeps adapters out of module code
* preserves testability
* keeps construction centralized
