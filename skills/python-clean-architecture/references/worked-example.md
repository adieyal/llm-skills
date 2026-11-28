# Reservation example

Starting stock is 5. A request for 2 updates stock to 3 and returns
`ReservationResult(remaining=3)`. A request for 6 raises
`ReservationRejected` and leaves stock at 5.

| Step | Owner | Responsibility |
|---|---|---|
| Parse two integers and present the outcome | `delivery/cli.py` | Map input and output at the boundary |
| Construct the facade with its stock adapter | `composition.py` | Constructor wiring |
| Receive the request | `modules/reservations/facade.py` | Delegate to the application workflow |
| Read, decide, and write | `modules/reservations/application.py` | Read through `Stock`, ask the domain for the new balance, and persist success |
| Validate quantity and calculate remaining stock | `modules/reservations/domain.py` | Apply the rule using values |
| Store remaining stock | `persistence/stock.py` | Implement the capability's `Stock` port |

The package root exposes the facade, result, and error. The adapter imports
`Stock` from the capability's `ports.py`.

The starter is a single-process CLI using in-memory state. If the workflow
moves to a shared store, define an atomic update or a unit-of-work port with the
isolation or locking needed by the invariant. The application must own that
scope. Add an adapter test with competing requests or a failing write, using
the store's real transaction behavior.

Test the domain with values, the public workflow with a fake port, and the
adapter through its contract. Check that rejection leaves state unchanged.
