# Audit checklist

A module audit records every item. A diff review records every item that applies to the touched layers and marks the rest `N/A` with a reason. The rules are in the cleancut standard (`cleancut standard`); a `CA` id means `cleancut check` covers part of the item, and `cleancut explain CA0nn` shows the rule.

## How to run it

1. Set the scope: the module, its adapters, its composition, its delivery callers and its tests. For a diff, name the base revision and include uncommitted files.
2. Run the mechanical checks on the scope and on the base, and keep the output. Report only findings missing on the base as new.
   ```sh
   cleancut check
   rg -n "modules\.<module>\.(application|domain|facade)" src tests --glob '!**/modules/<module>/**' --glob '!tests/**/<module>/**'
   rg -n "^from |^import " src/<package>/modules/<module>   # read every line
   ```
3. Read the code for every remaining item. A green checker, a suppression, an ADR or a docstring is never `PASS` evidence on its own.
4. Trace every public facade method end to end: delivery, facade, use case, domain, ports, adapters, composition.
5. Missing proof is a `FAIL`. Its severity is Low unless the unproven property is Critical or High.

## Report

```markdown
| Id | Result | Evidence (file:line) | Severity | Finding |
|----|--------|----------------------|----------|---------|
| E3 | FAIL | src/app/modules/orders/__init__.py:4 | Medium | Exports `Order` (methods `approve`, `cancel`) although no port exchanges it; callers can change state past the facade. Return a DTO. |
| P1 | PASS | src/app/persistence/sql/orders.py:12,21 | | Both queries filter by workspace. |
```

For each `FAIL` give the impact, the boundary it should sit behind, and the migration step. Close with what the audit did not cover, such as security beyond tenant scope, concurrency and retries.

## Items

Default severity in brackets. Raise it when the observed impact is worse.

### S. Structure and ownership

- **S1** [Low] The module and the package follow the layout. (CA001, CA002)
- **S2** [High] One owner and one writer for each record: no code outside the module's adapters writes what the module owns.
- **S3** [Low] Every file serves a real operation; no empty scaffolding or speculative ports.
- **S4** [High] Every changed decision, with its allow, reject and skip paths, sits in the owning module's domain or use case.

### E. Public surface

- **E1** [Low] The root only re-exports, with a matching `__all__`. (CA016)
- **E2** [Medium] It exports every type callers and adapters need.
- **E3** [Medium] It exports nothing else: no use case, helper, domain error, or entity that no port exchanges. (CA016, CA017)
- **E4** [Medium; High if a caller writes through it] No exported class except the facade, Protocols, Enums and exceptions has public behaviour. An entity exported for a port is called only by adapters. (CA017)
- **E5** [Medium; High if the importer writes] Nothing outside the module imports a submodule. (CA004)
- **E6** [Low] Every export has a consumer outside the module.

### F. Facade

- **F1** [High] Each method shapes input and delegates to one use case: no decisions, writes, transactions or error translation. (CA015)
- **F2** [Medium] It constructs no adapter and exposes no use case or port.
- **F3** [Medium] It returns DTOs or primitives, fully typed. (CA010)
- **F4** [Critical] In a multi-tenant system, every method takes the scope and passes it to every port call.

### A. Application

- **A1** [Medium] One use case per operation, with `execute` as its only public method and keyword-only dependencies. (CA013, CA014)
- **A2** [Medium] Imports are limited to its own module, other modules' roots, `shared`, the standard library without I/O, and the allow list. (CA003, CA006)
- **A3** [Medium] Ports are typed Protocols in `ports.py` describing capabilities, not decisions. Batch reads take ids and return mappings. (CA007, CA008, CA010)
- **A4** [High] The use case chooses the transaction scope through a `UnitOfWork` port. No external I/O runs inside it or under a lock, and effects run after commit. (CA009)
- **A5** [Low] One base error per module with `StrEnum` codes. Domain errors are translated with `from exc`. No HTTP status. (CA012)
- **A6** [Medium] Time and ids come from ports or arguments. (CA018)

### D. Domain

- **D1** [Medium] Pure imports. Time, ids and settings arrive as arguments. (CA005, CA018)
- **D2** [Medium] Each object has the right contract (entity, value object, aggregate, pure function), and methods allow only legal transitions.
- **D3** [Low] Frozen values protect nested data where an invariant depends on it.
- **D4** [Medium] Domain errors describe broken rules and never leave the module.

### P. Adapters

- **P1** [Critical] Every query and write is scoped to the tenant or workspace, when the system has one. A lookup by id alone fails.
- **P2** [High] Adapters decide nothing: no statuses, business timestamps, eligibility or retention. (CA018)
- **P3** [Medium] Rows and payloads are mapped to module types. Exceptions are translated with `from exc`. Every network call has a timeout. (CA022)
- **P4** [High] Locks and transactions are opened only through the unit of work.
- **P5** [Medium] Adapters import module roots only, and take configuration as constructor arguments. (CA003, CA004, CA019)

### C. Composition

- **C1** [High] It only constructs: no I/O, loops, `try` or business branching. An unknown adapter identifier fails. (CA021)
- **C2** [Low] Shared technical adapters such as the clock are built once in `platform`, not copied per module.

### L. Delivery

- **L1** [High if it writes, else Medium] Delivery parses, calls the facade and maps results. It holds no business logic and imports module roots only. (CA003, CA004)
- **L2** [High] No old path keeps running beside the module. Every former caller goes through the facade.
- **L3** [Medium] Jobs and commands take serializable ids, carry the scope explicitly, and keep their retry and idempotency behaviour.

### T. Tests

- **T1** [Medium] Domain tests cover each legal transition, each refusal, empty input and numeric boundaries.
- **T2** [Medium] Use-case tests use fake ports, check error codes, and assert effect order (commit before notify) where it matters.
- **T3** [Medium; Critical for scope] Adapter tests prove scope, mapping in both directions, missing records, exception translation and timeouts.
- **T4** [Low] Only the module's own tests import its internals.

## Severity

| Level | Meaning |
|---|---|
| Critical | Tenant leak, data loss or corruption |
| High | A rule in the wrong owner, causing different behaviour on different paths; I/O inside a transaction or lock; a facade bypass that writes |
| Medium | A boundary broken without a current change in behaviour |
| Low | Hygiene, naming, missing proof |
