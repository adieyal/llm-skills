Use this as a reusable skill section for designing and auditing the domain layer of a business module.

---

# Business Module Domain Audit Guide

A business module should not be judged by whether it has a `domain/` folder. It should be judged by whether the module has a clear semantic center, owned concepts, enforced invariants, and clean boundaries from transport, infrastructure, and presentation concerns.

The core question is:

**Does this module model business meaning and business rules, or does it mostly contain typed containers and orchestration glue?**

If it is mostly the latter, the module may look structured, but it is not yet well designed.

---

# 1. First principle: typed models are not the same as domain models

A common failure mode is to treat any validated class, dataclass, or schema as domain.

That is wrong.

A true domain model should encode one or more of the following:

- business concepts
- invariants
- legal state transitions
- business rules
- meaningful terminology owned by the module
- behavior central to the module’s purpose

A typed structure with loose fields is often just a DTO, contract, or transport shape.

## Audit rule

When reviewing a model, ask:

- Does this model represent a business concept the module owns?
- Does it enforce a real rule?
- Would this still exist if transport and UI changed?
- Is it used to make business decisions, or only to move data around?

If it mostly moves data around, it is probably not domain.

---

# 2. Identify the real semantic center

Every good business module has a center of gravity.

Examples:

- pricing and margin rules
- reconciliation and settlement logic
- availability and stock state transitions
- recipe costing and substitution policy
- analytics resolution semantics
- conversation context resolution
- invoice lifecycle rules
- eligibility and compatibility rules

## Design rule

Build the domain around the hardest business decisions, not the easiest schemas.

If the most sophisticated logic lives in facades, helpers, infrastructure adapters, or random services, then the domain is hollow.

---

# 3. Separate four kinds of things that are often mixed

Weak modules often mix distinct concerns inside `domain/`. Separate them deliberately.

## A. Domain concepts

These belong in domain:

- entities
- value objects
- policies
- rules
- aggregates
- state transitions
- domain services
- domain exceptions

These represent business meaning and business constraints.

## B. Application orchestration

These usually do not belong in domain:

- workflow sequencing
- cross-port coordination
- session handling
- retry logic
- tool invocation planning
- adapter composition
- command/query orchestration

These are about how the system gets work done.

## C. Integration and transport contracts

These do not belong in domain:

- API request/response schemas
- event payloads
- job payloads
- connector-specific shapes
- serializer/view contracts
- interpreter payloads

If the class exists because two components need to exchange data, it is a boundary contract, not a domain concept.

## D. Presentation shapes

These usually do not belong in domain:

- widgets
- rendered summaries
- markdown-oriented response objects
- chart/table payloads
- export layouts

If the structure is optimized for rendering rather than business meaning, it is not domain.

## Audit rule

For every file in `domain/`, classify it:

- domain
- application
- integration contract
- presentation
- infrastructure/shared interface

If many files classified as non-domain live in `domain/`, the boundary is weak.

---

# 4. Look for ownership, not convenience

A weak module often reuses shared or external concepts and pretends to own them locally.

Examples:

- re-exporting framework enums as “local value objects”
- subclassing generic shared message classes and calling them domain
- placing external service exceptions in domain
- relying only on shared vocabulary without defining module language

## Design rule

A module should own the concepts central to its purpose.

Ask:

- What vocabulary is specific to this module?
- Which types should still exist if the rest of the platform changed?
- Which concepts are merely shared infrastructure and should stay outside?

If the module cannot define its own meaningful language, it probably does not yet have a real domain core.

---

# 5. Domain exceptions must describe domain failure

A common design mistake is to put all module-related exceptions in domain, including transport and dependency failures.

That weakens the boundary.

## Domain exceptions should represent:

- invalid business transitions
- impossible business states
- violated invariants
- ambiguous or incomplete business intent
- unsupported operations under module rules

## Non-domain exceptions usually represent:

- network or transport failure
- storage failure
- adapter mismatch
- parsing/serialization failure
- connector problems
- cache or service unavailability

## Audit rule

For each exception, ask:

- Is this meaningful in business terms?
- Would a domain expert care about this distinction?
- Does it reflect a violated rule, or just a failed dependency?

If it is just dependency failure, it does not belong in domain.

---

# 6. Beware of stringly-typed domain models

A weak domain often uses unconstrained strings for important concepts.

Examples:

- `kind: str`
- `status: str`
- `operator: str`
- `metric: str`
- `mode: str`
- `scope: str`
- `analysis_type: str`

Loose strings create:

- terminology drift
- hidden invalid states
- fragile switch logic
- accidental coupling
- weak discoverability

## Design rule

When vocabulary is known or bounded, promote it into:

- enum
- `Literal`
- dedicated value object
- constrained type
- explicit lookup controlled by policy

Do not leave important semantics as arbitrary strings unless the flexibility is truly required.

---

# 7. Avoid `dict[str, Any]` in the core domain

A domain model filled with `dict[str, Any]`, `list[dict[str, Any]]`, or generic metadata bags is a sign that modeling has stopped where it mattered most.

This usually means either:

- the concept is not yet understood
- the wrong thing is sitting in the domain layer

## Audit rule

For every `dict[str, Any]` in domain, ask:

- Is this a stable concept that deserves its own model?
- Is transport flexibility leaking inward?
- Are we using “metadata” to avoid deciding what the model means?

Generic metadata at the edge may be acceptable. Generic metadata at the center is usually design debt.

---

# 8. Model absence, inheritance, replacement, and clearing separately

This is one of the most common sources of bugs in stateful business modules.

A value slot often has more than two states. For example, a field may be:

- absent
- inherited
- explicitly set
- explicitly cleared
- reset to default

If the module uses plain `None` or empty collections for all of these, the model will drift into inconsistency.

## Example failure pattern

```python
filters = incoming.filters or current.filters
````

This collapses at least two different meanings:

* no filters supplied; inherit prior filters
* filters explicitly cleared; use no filters

Those are not the same operation.

## Design rule

Whenever state evolves across turns, updates, or overlays, explicitly represent:

* unchanged
* set
* clear
* inherit
* reset

Do not rely on truthiness for business semantics.

---

# 9. Put heuristics in the right place

Some modules need heuristic logic such as:

* regex extraction
* lexical matching
* confidence scoring
* fallback rewriting
* fuzzy matching
* lightweight classification

That is fine, but do not confuse interpretation support with core domain meaning.

## Audit rule

Ask of heuristic logic:

* Is this business-defining logic, or just interpretation support?
* Is it stable enough to be a domain service or policy?
* Is it really input interpretation that belongs in application?

## Design rule

If heuristics define business resolution, they may belong in domain as a policy/service.

If they mainly interpret external input, they belong in application.

Do not leave them in domain by accident.

---

# 10. Distinguish policy from mechanism

A strong module separates:

* **policy**: what should happen under business rules
* **mechanism**: how the system technically executes it

Examples of policy:

* which fields are cleared when topic changes
* how substitution eligibility works
* which metrics are compatible with which populations
* what counts as a valid comparison
* how ambiguity is resolved
* when inheritance is allowed

Examples of mechanism:

* fetching rows
* executing queries
* serializing payloads
* calling APIs
* storing records
* orchestrating transport

## Design rule

Policies belong in domain.
Mechanisms belong outside it.

If a rule changes because the business changed, that is domain.
If it changes because the infrastructure changed, it is not.

---

# 11. A good domain layer has meaningful operations, not just nouns

A module composed only of models is usually not enough.

Look for behavior such as:

* resolve
* validate
* normalize
* apply
* transition
* reconcile
* aggregate
* derive
* compare
* enforce
* calculate

These operations should center on business meaning.

## Audit rule

Ask:

* Where do the module’s hardest decisions live?
* Are business operations implemented in domain objects/services/policies?
* Or are domain models passive while real logic lives in facades, use cases, handlers, or adapters?

If the latter, the domain is probably decorative.

---

# 12. Use boundary tests for every file

A reliable audit technique is to ask four questions of every type or function.

## Question 1: Would this still exist if the API changed?

If yes, it may be domain.
If no, it is likely a transport contract.

## Question 2: Would this still exist if the UI changed?

If yes, it may be domain.
If no, it is probably presentation.

## Question 3: Would this still exist if the infrastructure changed?

If yes, it may be domain.
If no, it is probably infrastructure-coupled.

## Question 4: Does this encode business meaning or merely carry data?

If it only carries data, it is likely a DTO unless proven otherwise.

Apply this ruthlessly.

---

# 13. Audit semantic equality and emptiness explicitly

Weak designs often use structural shortcuts such as:

* comparing to a default instance to infer emptiness
* using `None` and empty collections interchangeably
* inferring business meaning from truthiness
* using defaults to imply state

These shortcuts become fragile as models evolve.

## Design rule

Important domain concepts should expose explicit semantic helpers where useful.

Examples:

* `is_empty()`
* `has_context()`
* `is_resolved()`
* `can_inherit()`
* `supports(metric)`
* `is_compatible_with(other)`
* `clears_existing_state()`

Do not hide semantics inside incidental structure.

---

# 14. A module should have a small number of true invariants and enforce them

A good audit does not only ask whether code is organized. It asks which invariants are protected.

Examples:

* a scope must include required partition keys
* a request must be compatible with grain/population/metric
* a state transition cannot skip a required prior state
* an aggregation rule must match metric semantics
* a response must not claim unsupported evidence
* a configuration overlay must not produce impossible combined state

## Audit rule

Ask:

* What can never legally happen in this module?
* Where is it enforced?
* Is it enforced in code, or only in comments?

Comments are not invariants.

---

# 15. Do not let “response schema” become fake domain

Some modules produce rich outputs. That often tempts people to treat the output structure as the domain.

Be careful.

A response object with:

* findings
* recommendations
* widgets
* caveats
* summaries
* evidence sections

may be useful, but it is often application composition or presentation, not domain.

## Design rule

Keep domain focused on generating, constraining, or validating the underlying business meaning. Let application/presentation layers package that meaning for delivery.

Otherwise the module becomes output-shaped instead of business-shaped.

---

# 16. Generic audit sequence

When reviewing a business module domain, follow this order.

## Step 1: Identify the business purpose

State clearly:

* what problem the module owns
* what decisions it is responsible for
* what invalid usage it must reject

If that cannot be stated crisply, the module is underdefined.

## Step 2: Inventory and classify the types

For each file/type, mark it as:

* domain
* application
* transport contract
* presentation
* infrastructure/shared interface

Then move misplaced concepts mentally or physically.

## Step 3: Identify owned vocabulary

List the terms that should be first-class:

* statuses
* states
* modes
* keys
* categories
* operators
* policies
* compatibility concepts

Promote them out of loose strings where appropriate.

## Step 4: Identify invariants

List what must always be true.
Then locate where each rule is enforced.

If there is no enforcement point, the design is weak.

## Step 5: Find the real behavior

Locate the hardest business logic.
Check whether it lives in domain or elsewhere.

If domain is passive and other layers own the reasoning, the design is inverted.

## Step 6: Audit update semantics

For all mutable/evolving state, verify distinction between:

* absent
* inherit
* set
* clear
* reset

If these collapse together, bugs are likely.

## Step 7: Find escape hatches

Look for:

* `Any`
* `dict[str, Any]`
* free-form strings
* magic metadata
* ad hoc flags
* undocumented heuristics

These usually signal unclear modeling.

## Step 8: Split domain and dependency failures

Move service/transport/adapter failures out of domain exceptions.

## Step 9: Recheck ownership

Ask whether the module truly owns its supposed vocabulary and rules.

## Step 10: Simplify until the center is obvious

The design should make it easy to answer:

* what this module means
* what it protects
* what it computes
* what it refuses

If that is still fuzzy, the design is not finished.

---

# 17. Signs the domain is healthy

A domain layer is in good shape when most of these are true:

* its core concepts are obvious
* important rules are encoded, not implied
* it contains real behavior, not just containers
* transport contracts are outside domain
* presentation shapes are outside domain
* infrastructure failures are outside domain
* important vocabularies are typed
* update semantics are explicit
* policies are separated from mechanism
* the hardest business reasoning is centralized and testable
* the module could survive API/UI/infrastructure change without losing identity

---

# 18. Signs the domain is weak

A domain layer is in trouble when several of these are true:

* `domain/` mostly contains schemas and aliases
* business logic lives in facade/use cases/adapters instead
* important concepts are loose strings everywhere
* `Any` and metadata bags sit in core models
* boundary contracts are treated as domain
* output formatting models dominate the package
* exceptions describe adapter failures instead of rule violations
* update semantics rely on truthiness
* equality to a default object is used as a semantic test
* ownership of terminology is unclear
* invariants cannot be stated clearly

---

# 19. Instruction block for another LLM

When designing or reviewing the domain layer of a business module, do not equate typed containers with real domain design. First identify the module’s business purpose, owned concepts, vocabulary, and invariants. Keep only business-owned meaning, rules, policies, transitions, and domain-relevant exceptions in the domain layer.

Move request/response contracts, adapter payloads, UI output shapes, and dependency failures out of domain. Eliminate unconstrained strings, `Any`, metadata bags, passive models, truthiness-based state semantics, and accidental heuristics from the core domain. Make the module’s semantic center unmistakable: what it means, what it protects, what legal states and transitions exist, and what invalid conditions it refuses.
