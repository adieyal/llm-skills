---
name: python-clean-architecture
description: Bootstrap or audit a Python project using capability modules with a single public facade, separate adapter ports, inward dependencies, and pre-commit architecture checks. Use when designing or changing business workflows in a project that uses this layout, adding its architecture linters, or reviewing its boundaries.
---

# Python clean architecture

Start with the operation and its current owner. Trace the caller, facade method,
application workflow, domain decision, persistence writer, and transaction scope.
A change to an existing rule stays with its owner. Put a new business decision in
the owning capability, including its allow, reject and skip paths. A change that
moves an operation across a boundary must move the decision and write together.

- The capability root exposes one facade and the types callers take, receive or
  handle. Keep use cases, policy helpers and constructed instances private.
- The capability owns its outbound contracts in `ports.py`. Adapters implement
  those contracts. Delivery uses the caller API.
- The facade delegates. Application coordinates inputs, domain decisions and
  effects. Domain code expresses business invariants with framework-free types.
  Use a unit-of-work port when several steps need one transaction. Application
  chooses the scope and the adapter executes it.
- Delivery parses and maps. Persistence stores and reads. Integrations handle
  external effects. Composition constructs and injects dependencies.
- A capability calls another through its public API. Check ownership and
  transaction boundaries before introducing a cross-capability write.

## Workflows

- **Bootstrap a new project.** Read [setup](references/setup.md), run
  `scripts/bootstrap.py` against a new directory and exercise the starter CLI
  and checks. The starter uses a reservation workflow with a fake adapter.
- **Add or change a capability.** Record a concrete input and expected result for
  each changed rule. Settle unspecified business outcomes with the user before
  implementing them. Use the [worked example](references/worked-example.md) for
  placement and test boundaries. Use the checklist for the touched operation.
- **Install checks in an existing project.** Read [setup](references/setup.md).
  Map actual paths and dependencies, keep the repo's current tooling, and prove
  the check rejects a real violation before relying on it.
- **Audit a module or diff.** Use the [compliance checklist](references/compliance-checklist.md).
  A requested audit reports evidence and leaves edits to an implementation task.
