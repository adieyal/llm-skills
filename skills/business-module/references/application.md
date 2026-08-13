# Application Layer Design & Audit Guide

The application layer is where business workflows are coordinated. It is not the domain, but it is also not glue code. A good application layer is disciplined about orchestration, boundary shaping, update semantics, and use of ports.

The core question is:

**Does the application layer coordinate business work cleanly, or has it become a dumping ground for parsing, policy, framework leakage, and ad hoc logic?**

---

# 1. What the application layer is for

Application exists to answer:

- what workflow should run
- in what order
- with which dependencies
- against which current state
- with which explicit input/update semantics
- and what result should be returned

It should coordinate domain behavior, not replace it.

## Application owns

- use-case orchestration
- command/query records
- boundary DTOs
- input normalization/parsing
- coordination across ports
- update semantics for partial changes
- transaction-shaped sequencing

## Application does not own

- business invariants better expressed in domain
- ORM/framework/network mechanics
- presentation or widget layout logic
- generic utility clutter
- vague “helper” functions with unclear ownership

---

# 2. The biggest failure mode: service soup

A weak application layer often becomes one of these:

- one giant `use_cases.py`
- many unrelated methods on one “service” class
- random helper functions scattered across facade, inputs, and use cases
- orchestration mixed with policy and parsing

## Audit rule

Ask:

- does each use case correspond to a clear business action or query?
- are unrelated workflows grouped together only for convenience?
- is there one place where this workflow obviously lives?

If the answer is fuzzy, the application layer is decaying.

---

# 3. Use cases should be cohesive transactions, not bags of methods

A use case should read like a coherent unit of work.

Examples:

- create invoice
- reconcile payment
- calculate recipe cost
- resolve analytics request
- update stock status
- compile copilot response context

Each use case should:
- accept one clear command/query or a small parameter set internal to the module
- call ports as needed
- invoke domain logic/policies
- persist resulting changes where needed
- return a result DTO or domain-neutral outcome

## Smell

If one use case class handles:
- creation
- update
- deletion
- querying
- formatting
- adapter translation

then it is too broad.

---

# 4. Application DTOs are boundary records, not mini-domain models

Application DTOs are often necessary, but easy to misuse.

Good uses:
- command/query records
- response DTOs
- internal boundary results returned by ports
- immutable summaries

Bad uses:
- encoding domain rules in DTO `__post_init__`
- stuffing policy decisions into DTO methods
- using DTOs as a substitute for real domain concepts

## Audit rule

For every DTO, ask:

- is this just carrying data between application boundaries?
- or is this pretending to be domain while avoiding real modeling?

If it owns business meaning, it probably belongs in domain.
If it exists only to cross a boundary, it is a DTO.

---

# 5. Input normalization belongs here, but it must stay controlled

The application layer is the right place for:
- parsing strings into enums or value choices
- normalizing aliases
- building commands from primitive facade inputs
- handling strict input coercion

But this goes wrong when `inputs.py` becomes:
- a policy engine
- a fuzzy interpretation dump
- a second facade
- a hidden source of business rules

## Good rule

`inputs.py` may interpret caller-facing shapes into internal command/query shapes.

It must not become the place where core business rules live.

---

# 6. Explicit update semantics are mandatory

This is one of the most important application concerns.

Many workflows involve partial updates, patches, layered config, or multi-turn state. Application must distinguish:

- unchanged
- inherited
- explicitly set
- explicitly cleared
- reset to default

Do not collapse these with:
- truthiness
- `None`
- empty list
- default instance comparison

## Bad

```python
filters = incoming.filters or current.filters
````

## Better

Use explicit action semantics:

* `UNCHANGED`
* `SET(value)`
* `CLEAR`
* `INHERIT`
* `RESET`

If a workflow supports partial update and you do not model this explicitly, bugs are already being stored for later.

---

# 7. Put policy in domain, but application decides when to invoke it

The application layer often needs to choose which domain operation to apply and in what order.

That is fine.

But it should not silently absorb business policy.

## Good split

Application:

* load prior state
* choose the right workflow path
* call domain policies/entities
* persist results

Domain:

* decide whether a transition is legal
* decide whether two states are compatible
* compute derived business meaning
* enforce invariants

## Audit rule

If a business rule changes and you would need to edit application code rather than domain, check whether policy is misplaced.

---

# 8. Ports should support workflow, not define it

Application depends on ports. That does not mean ports should become workflow abstractions.

Bad port design often appears as:

* `resolve_customer_status`
* `recommend_plan`
* `choose_strategy`
* `interpret_query`

Those are not mechanical capabilities. They are business/application reasoning.

## Good port design

Ports should do things like:

* `get_customer`
* `list_invoices`
* `save_order`
* `fetch_sales_summary`
* `store_memory_entries`

The application layer composes these into the workflow.

---

# 9. Avoid framework-shaped application code

Application should not leak infrastructure concepts inward.

Bad signs:

* DataFrames in DTOs or ports
* ORM models in use cases
* HTTP request/response objects
* Pydantic request models used as internal commands
* transport-layer schema names leaking into business workflows

Application should feel business-oriented, not transport-oriented.

---

# 10. Query/use-case split is usually worth it

Where helpful, distinguish:

* commands: mutate state
* queries: read/compile information
* orchestrators: coordinate more than one command/query or multi-step workflow

This helps prevent one giant “service” layer.

Do not overdo it. Use the split when it clarifies responsibility.

---

# 11. Facade should not become an application bypass

A common failure pattern is:

* facade accepts primitives
* facade parses them
* facade applies policy
* facade calls ports
* facade formats result

At that point the application layer is decorative.

## Audit rule

Ask:

* if I removed the facade, where would the workflow still live?
* is the facade only shaping input and delegating?
* or is it secretly the real use-case layer?

If the facade owns the workflow, the layering is fake.

---

# 12. Application audit sequence

Use this sequence when reviewing a module.

## Step 1: List the workflows

Identify the actual business workflows the module supports.

## Step 2: Find where each workflow lives

Each workflow should have one obvious home.

## Step 3: Classify all application types

For each file/type/function, classify it as:

* use case
* DTO
* input normalization
* port
* orchestration helper
* misplaced domain logic
* misplaced transport/presentation logic

## Step 4: Check update semantics

Look for truthiness-based partial update behavior and replace it with explicit actions.

## Step 5: Check port verbs

Ports should expose capabilities, not decisions.

## Step 6: Check framework leakage

Remove DataFrames, ORM types, HTTP types, schema classes, and other framework artifacts.

## Step 7: Check facade thinness

Make sure the facade shapes inputs and delegates. No hidden business workflow.

---

# 13. Signs the application layer is healthy

* workflows are obvious and cohesive
* ports are mechanical and minimal
* DTOs are dumb boundary records
* input normalization is explicit and contained
* update semantics are explicit
* facade is thin
* framework concerns stay out
* domain policies are invoked, not reimplemented

---

# 14. Signs it is weak

* one giant service blob
* facade doing real business work
* ports with decision verbs
* DTOs encoding business rules
* truthiness-based patch semantics
* framework types in ports or DTOs
* random helpers with no clear layer ownership
* workflow logic smeared across facade, inputs, and adapters

---

# 15. Instruction block for another LLM

When designing or reviewing the application layer of a business module, treat it as the owner of workflows, boundary shaping, use-case coordination, and explicit update semantics. Do not let it become either a fake domain layer or an infrastructure dump.

Use cases should be cohesive business transactions or queries. DTOs should be dumb boundary records. Ports should expose mechanical capabilities only. Input normalization should convert external caller shapes into internal commands/queries without absorbing core business policy. The facade should remain thin and delegate to application workflows rather than bypassing them.

Aggressively remove framework leakage, service-soup structure, truthiness-based partial updates, and decision-making ports. Make update semantics explicit wherever state can be partially changed.
