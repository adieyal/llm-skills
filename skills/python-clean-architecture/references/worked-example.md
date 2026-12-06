# Worked example

The starter that `cleancut init` creates is the reference. Starting stock is 5. Reserving 2 leaves 3 and returns `Reservation(reserved=2, remaining=3)`. Reserving 6 raises `ReservationError` with code `not_enough_stock` and leaves stock at 5.

| Step | File | Does |
|---|---|---|
| Parse two integers, get the facade from `container()`, print the result, map the error to exit status 1 | `delivery/cli.py` | Delivery |
| Bind the adapters and the facade in an `injector` Module; `container()` returns the Injector | `composition.py` | Composition |
| Take the request and delegate | `modules/reservations/facade.py` | Facade |
| Open the unit of work, read, ask the domain, save, return a DTO; translate refusals | `modules/reservations/application/use_cases.py` | Use case |
| Refuse non-positive or excessive requests; compute what remains | `modules/reservations/domain.py` | Domain |
| Declare `Stock` and `UnitOfWork` | `modules/reservations/application/ports.py` | Ports |
| Store the count; serialise reservations with a lock | `persistence/stock.py` | Adapters |

Tests prove each layer once: the domain with plain values, the use case with fakes that share an event log (`begin, read, save 3, commit`), and the adapters with 80 competing threads for 50 units.

## Growing it

**A notification after a reservation.** Add a `Notifier` port, an adapter in `integrations/<provider>/notifier.py` that takes its URL and timeout in its constructor, and add a `@provider` for it in the module's composition `Module`. The use case calls `notifier.reserved(...)` after the `with` block, so a failed commit sends nothing.

**Another module that needs stock.** An `orders` module whose use case must reserve stock imports `Reservations` from `modules.reservations` (the root) and receives the facade through its constructor. The use case in `orders` owns the order decision; `reservations` keeps owning the stock rule.

**A real database.** Replace `InMemoryStock` and `LockingUnitOfWork` with adapters in `persistence/sql/`. `atomic()` opens the transaction, and `available()` reads with a row lock inside it. The composition `Module` picks them from configuration. Nothing inside `modules/` changes.

**Several workspaces.** Add `workspace_id` to the facade method, the use case and every port method, and filter every query by it. Test that one workspace never reads another's stock.
