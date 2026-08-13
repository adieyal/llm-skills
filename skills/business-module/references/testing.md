# Testing Rules

Testing must reinforce the module boundary rather than blur it.

The main split is simple:

- **unit tests** verify domain and application behavior without real IO
- **integration tests** verify infrastructure adapters against real systems

Do not mix the two.

---

## 1. Unit tests (TEST-001)

Unit tests exercise:

- domain invariants
- domain policies
- entities/value objects
- application workflows
- use case sequencing
- input normalization
- explicit update semantics

Unit tests use:

- fake ports
- in-memory adapters
- pure data fixtures

Unit tests never touch:

- databases
- HTTP services
- filesystems
- queues
- cloud services
- framework runtime

### Directory

```text
tests/module_tests/<module_name>/unit/
````

### Rules

* Unit tests import the module via its public API where appropriate
* Unit tests may import module internals when directly testing domain/application logic
* Fakes should implement module ports
* Unit tests should prove business behavior, not infrastructure wiring

### Example

```python
from backend.modules.customer_notes.facade import CustomerNotesModule
from backend.modules.customer_notes import CustomerNotesStorePort

class FakeCustomerNotesStore(CustomerNotesStorePort):
    def __init__(self) -> None:
        self.notes: dict[str, list[str]] = {}

    def add_note(self, *, customer_id: str, body: str) -> None:
        self.notes.setdefault(customer_id, []).append(body)

    def list_notes(self, *, customer_id: str):
        return []

def test_add_note_rejects_empty_body() -> None:
    module = CustomerNotesModule(store=FakeCustomerNotesStore())

    try:
        module.add_note(customer_id="cust-1", body="   ")
        assert False, "Expected an exception"
    except Exception:
        pass
```

---

## 2. Integration tests (BM-TEST-002)

Integration tests exercise:

* concrete adapter behavior
* translation across the port boundary
* real DB/API/storage interactions
* exception translation at adapter boundaries
* DI composition where needed

Integration tests use:

* real adapters
* real systems or controlled test environments
* minimal mocking

### Directory

```text
tests/infra_tests/<adapter_group>/
```

### Rules

* Test the adapter, not the entire module stack unless the goal is composition verification
* Use real infrastructure behavior wherever feasible
* Validate that framework/transport exceptions are translated correctly
* Validate data mapping at the boundary

---

## 3. Never mix unit and integration concerns (BM-TEST-003)

This is a hard rule.

Do not write tests that are:

* half-real and half-mocked
* called “unit” but hit the DB
* called “integration” but mostly mock away the adapter

If a test needs both business logic and real infrastructure, split it:

* one unit test for business behavior
* one integration test for adapter behavior

---

## 4. What to test by layer

## Domain tests

Test:

* invariants
* validation
* legal and illegal state transitions
* policies
* typed vocabularies
* semantic helpers

Do not test:

* persistence
* transport
* serialization frameworks

## Application tests

Test:

* use case orchestration
* port interaction
* command/query handling
* explicit update semantics
* error translation from parsing/input mapping into module errors where applicable

Do not test:

* DB execution
* HTTP client behavior
* framework serialization

## Infrastructure tests

Test:

* port implementation correctness
* mapping in and out of external systems
* exception translation
* transaction/mechanical behavior

Do not test:

* core domain invariants here unless the adapter specifically enforces a boundary translation contract

---

## 5. Fixture guidance

Prefer:

* small explicit fixtures
* fake adapters with deterministic state
* scenario-based test data tied to business rules

Avoid:

* giant shared fixtures with unclear meaning
* magic setup hidden in helpers
* fixtures that smuggle in production behavior

---

## 6. Testing public API vs internals

Use this rule:

* test domain/application internals directly when verifying their own logic
* test the facade when verifying the supported behavioral entrypoint
* test ports through fake implementations in unit tests
* test concrete adapters directly in integration tests

Do not force everything through the facade if it makes domain/application tests less precise.

---

## 7. Test naming guidance

Prefer names that state business behavior or boundary behavior clearly.

Good:

* `test_rejects_empty_note_body`
* `test_clearing_filters_differs_from_inheriting_filters`
* `test_repo_translates_integrity_error_to_module_error`

Bad:

* `test_use_case_1`
* `test_happy_path`
* `test_service`

---

## 8. Minimum coverage expectations

A new capability is not done unless it has:

* unit tests for new domain/application behavior
* integration tests for any new adapter behavior
* tests for negative/invalid states, not only happy paths

Critical areas that must have negative tests:

* invariants
* illegal state transitions
* update semantics
* adapter exception translation
* port boundary mapping

---

## 9. Testing checklist

* [ ] Domain behavior tested without real IO
* [ ] Application workflows tested with fake ports
* [ ] Partial update semantics tested explicitly
* [ ] Negative cases covered
* [ ] Adapters tested against real systems
* [ ] External exceptions translated correctly
* [ ] No hybrid unit/integration tests
* [ ] Tests make it obvious whether failure is business logic or infrastructure wiring

---

## 10. Instruction block for another LLM

When testing a business module, separate business behavior from infrastructure behavior. Use unit tests for domain and application logic with fake ports only. Use integration tests for concrete adapters against real systems. Do not mix the two. Test invariants, illegal states, explicit update semantics, and exception translation. Prefer small, explicit, business-meaningful tests over broad, ambiguous scenarios.
