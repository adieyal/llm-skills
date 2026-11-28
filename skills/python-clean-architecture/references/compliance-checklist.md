# Architecture compliance checklist

State the inspected revision or working tree, the audit scope, and which
operations and contracts it includes. For a module audit, trace each public
operation and any changed contract. For a diff, trace the changed operations
and their callers and writers, including relevant code outside the diff.

Record `PASS`, `FAIL`, `N/A`, or `UNVERIFIED` per item. Cite a file and line,
symbol, or exact command and result. Give a reason for `N/A`. For failures,
name the consequence and the intended owner or corrective action.

| Item | Evidence to inspect |
|---|---|
| Capability ownership | Identify the owner of every changed decision. Follow each allow, reject, retry, and skip path to its authoritative writer. |
| Caller API | Inspect root bindings and their origins and consumers. Expect one facade and only types needed for its methods, results and errors. |
| Adapter contract | Inspect `ports.py` and its consumers. Expect capability-owned protocols and types their signatures need. |
| Facade | Trace each method to its application owner. Inspect facade methods for decisions, writes and transaction management. |
| Application | Trace the ordering of calls, decisions and effects. Confirm it calls ports and returns boundary types. For operations needing atomicity, inspect the chosen unit-of-work scope and failure behavior. |
| Domain | Inspect imports, inputs and outputs. Confirm business invariants are expressible and testable with framework-free values and no side effects. |
| Adapters | Confirm implementations translate between port types and the backing service. Inspect queries, side effects, rollback behavior and any required tenant or authorization scope. |
| Composition | Trace dependency construction. Confirm runtime work and business decisions stay with their owners. |
| Delivery | Follow real CLI, HTTP or job entrypoints. Confirm parsing and error mapping occur at the boundary and operations enter through the facade. |
| Imports | Run the shared architecture check. Verify contracts cover the scoped packages, including the public and adapter surfaces. Inspect any exceptions and report baseline violations separately. |
| Behavior | Run pure domain tests, workflow tests using fake ports, and focused adapter tests where applicable. Exercise success, rejection without mutation, and rollback or concurrency where the operation requires them. |

For a write path, record the entrypoint, facade method, application owner,
decision, writer, and transaction scope in one trace. A green import graph
covers dependency direction. Use the trace to establish behavioral ownership.
