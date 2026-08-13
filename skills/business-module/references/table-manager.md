# Customer Notes Module — Complete Reference

Reference implementation of a small business module that stores and retrieves customer notes without leaking infrastructure concerns into the module.

## File Listing

```text
backend/modules/customer_notes/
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
        ├── add_note.py
        └── list_notes.py

backend/infrastructure/customer_notes_storage/
├── __init__.py
├── adapters.py
└── factory.py
````

## Domain

### Exceptions

```python
class CustomerNotesError(Exception):
    """Base exception for customer notes module."""

class InvalidCustomerIdError(CustomerNotesError):
    def __init__(self, customer_id: str):
        super().__init__(f"Invalid customer id: {customer_id}")

class EmptyNoteError(CustomerNotesError):
    def __init__(self) -> None:
        super().__init__("Note content cannot be empty")
```

### Value objects

```python
from dataclasses import dataclass

from .exceptions import EmptyNoteError, InvalidCustomerIdError

@dataclass(frozen=True)
class CustomerId:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip()
        if not normalized:
            raise InvalidCustomerIdError(self.value)
        object.__setattr__(self, "value", normalized)

@dataclass(frozen=True)
class NoteBody:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip()
        if not normalized:
            raise EmptyNoteError()
        object.__setattr__(self, "value", normalized)
```

### Entities

```python
from dataclasses import dataclass
from datetime import datetime

from .value_objects import CustomerId, NoteBody

@dataclass(frozen=True)
class CustomerNote:
    customer_id: CustomerId
    body: NoteBody
    created_at: datetime
```

## Application

### DTOs

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class NoteView:
    customer_id: str
    body: str
    created_at: datetime

@dataclass(frozen=True)
class AddNoteCommand:
    customer_id: str
    body: str
```

### Inputs

```python
from .dtos import AddNoteCommand

def build_add_note_command(*, customer_id: str, body: str) -> AddNoteCommand:
    return AddNoteCommand(customer_id=customer_id, body=body)
```

### Ports

```python
from typing import Protocol

from .dtos import NoteView

class CustomerNotesStorePort(Protocol):
    def add_note(self, *, customer_id: str, body: str) -> None: ...
    def list_notes(self, *, customer_id: str) -> list[NoteView]: ...
```

### Use cases

```python
from ...domain.value_objects import CustomerId, NoteBody
from ..ports import CustomerNotesStorePort
from ..dtos import AddNoteCommand

class AddNoteUseCase:
    def __init__(self, store: CustomerNotesStorePort):
        self._store = store

    def execute(self, command: AddNoteCommand) -> None:
        customer_id = CustomerId(command.customer_id)
        body = NoteBody(command.body)
        self._store.add_note(customer_id=customer_id.value, body=body.value)
```

```python
from ..dtos import NoteView
from ..ports import CustomerNotesStorePort

class ListNotesUseCase:
    def __init__(self, store: CustomerNotesStorePort):
        self._store = store

    def execute(self, *, customer_id: str) -> list[NoteView]:
        validated_customer_id = customer_id.strip()
        return self._store.list_notes(customer_id=validated_customer_id)
```

## Facade

```python
from .application.inputs import build_add_note_command
from .application.ports import CustomerNotesStorePort
from .application.use_cases.add_note import AddNoteUseCase
from .application.use_cases.list_notes import ListNotesUseCase
from .application.dtos import NoteView

class CustomerNotesModule:
    def __init__(self, store: CustomerNotesStorePort):
        self._add_note = AddNoteUseCase(store=store)
        self._list_notes = ListNotesUseCase(store=store)

    def add_note(self, *, customer_id: str, body: str) -> None:
        command = build_add_note_command(customer_id=customer_id, body=body)
        self._add_note.execute(command)

    def list_notes(self, *, customer_id: str) -> list[NoteView]:
        return self._list_notes.execute(customer_id=customer_id)
```

## Public exports

```python
from .facade import CustomerNotesModule
from .application.ports import CustomerNotesStorePort
from .application.dtos import NoteView
from .domain.exceptions import CustomerNotesError, InvalidCustomerIdError, EmptyNoteError

__all__ = [
    "CustomerNotesModule",
    "CustomerNotesStorePort",
    "NoteView",
    "CustomerNotesError",
    "InvalidCustomerIdError",
    "EmptyNoteError",
]
```

## Infrastructure adapter

```python
from backend.modules.customer_notes import CustomerNotesStorePort, NoteView

class DjangoCustomerNotesStore(CustomerNotesStorePort):
    def add_note(self, *, customer_id: str, body: str) -> None:
        ...

    def list_notes(self, *, customer_id: str) -> list[NoteView]:
        ...
```

## Why this example is correct

* no framework types in ports
* facade is thin
* domain owns real invariants
* application coordinates workflow
* infrastructure stays mechanical
* public API is small and consistent
