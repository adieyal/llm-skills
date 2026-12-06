---
name: python-clean-architecture
description: >-
  Where Python backend code goes and how its layers may depend on each other, following
  the cleancut standard: business modules with one facade, ports, use cases and a pure
  domain, plus persistence, integrations, platform, injector composition and delivery
  outside them. Use before adding or changing business behaviour (a workflow, endpoint,
  job, command or rule), when deciding where a new file belongs, when wiring adapters, when
  fixing a `cleancut check` finding, when bootstrapping a service or adopting cleancut in a
  repository, and when reviewing a module or diff for boundary, transaction or tenant-scope
  problems. Not for frontend work, copy or config tweaks, or test-only changes.
---

# Python clean architecture

The rules are the [cleancut](https://github.com/adieyal/cleancut) standard, and every rule in it is mandatory. Read the version the project pins: `cleancut standard` for all of it, `cleancut explain CA013` for one rule. If the command is missing, install the pinned release with `uv tool install git+https://github.com/adieyal/cleancut@<rev from .pre-commit-config.yaml>`. Existing code that breaks a rule is migration work, not a precedent.

The core, in one breath:

- A new business decision (a reason to allow, reject, skip, select, transform or keep a write) goes in a module. A change to an existing rule stays with its owner.
- A module is `__init__.py` (its only public surface), `facade.py` (one class that only delegates), `domain` (pure rules), and `application/` (`ports.py`, `dtos.py`, `errors.py`, `use_cases`).
- A use case is one class with `execute`. It loads through ports, asks the domain, writes through ports and returns a frozen DTO. It chooses the transaction scope through a `UnitOfWork` port.
- Adapters in `persistence/` and `integrations/` implement ports and decide nothing. Composition is `injector` Modules plus one `container()`. `delivery` parses, gets the facade from the container, calls it and maps the result.
- Time, ids and configuration come in from outside. Network calls have timeouts. A broad `except` re-raises.

## Steps

1. **Pick the mode.** Review returns findings and changes nothing. Design returns a concrete design and no code. Implementation changes the requested behaviour. State the mode and the files or modules in scope.
2. **Trace the operation.** Record its caller, facade method, use case, domain decision, writer and transaction scope. Place each new file by the standard's "Where code goes" table and list it with its layer before writing it. When a change fits no module or two, or needs a rule bent, ask before creating a module or moving ownership. When a rule's expected outcome is unspecified, ask.
3. **Do the work.**

   | Mode | Read | Deliver |
   |---|---|---|
   | Review | [Audit checklist](references/audit-checklist.md) | `PASS`, `FAIL` or `N/A` per item with `file:line` evidence, severity and the fix |
   | Design | The standard, [worked example](references/worked-example.md) | Facade methods, DTOs, errors and codes, ports, adapters, transaction scope, tests |
   | Implementation | The standard; [worked example](references/worked-example.md) for a new module | The smallest complete operation, then the audit items for the layers you touched |

4. **Verify.** Run `cleancut check` and the tests. Domain tests use plain values, use-case tests use fake ports, and adapter tests use the real technology. Run the check on the base revision too, and report only new findings as yours.
5. **Gate before saying done.** Trace every changed write and every caller of a new rule. Each operation, including its reject and skip paths, enters through the facade and has one use case. A green check, a suppression or an ADR does not pass this gate. Report remaining violations plainly.

## References

| Need | Read |
|---|---|
| The rules, layer by layer, with checker ids | `cleancut standard`, `cleancut explain CA0nn` |
| A module built end to end, and how to grow it | [Worked example](references/worked-example.md); `cleancut init` creates it |
| An audit or diff review | [Audit checklist](references/audit-checklist.md) |
| A new project, or adopting cleancut in an existing one | The [cleancut README](https://github.com/adieyal/cleancut#readme) |
