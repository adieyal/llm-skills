# Assumption audit: pattern catalogue

One section per part of "Make the Assumption Explicit". Each pattern names the unstated belief, the code shapes that suggest it, ripgrep commands that generate candidates, the conditions that make a candidate safe, the evidence that turns it into a finding, and the fix the article recommends. The `rg` commands are candidate generators, not verdicts: every hit still needs reading against "Safe when" and "Proof of a bug".

## P1. The Bug Was Never the Bug
- **Assumption:** Every place that answers the same business question (net sales, who may act on a record, what "this week" means) computes it the same way, so separate implementations will keep agreeing.
- **Smells:**
  - The same quantity computed in application code and in SQL: `sum(line.amount for line in lines)` beside `SELECT SUM(amount) FROM transaction_lines`.
  - A type-dependent rule handled in one implementation only: `if line.type == "refund": total -= line.amount` in Python, no matching `CASE` in the report query.
  - Two permission predicates for one action: `user.is_admin or record.owner_id == user.id` in the API, `user.is_admin` in a background job.
  - Two period definitions: Monday to Sunday in one report, the previous seven days in another; local time in a scheduled email, UTC in an endpoint.
- **Search:**
  - `rg -n -i 'SUM\([^)]*amount' -g '*.sql' -g '*.py' .` (aggregates that decide a money concept)
  - `rg -n 'type\s*==\s*["\x27](refund|credit|void|return)' .` (sign or inclusion rules keyed on type; check every sibling implementation has them)
  - `rg -n 'is_admin|is_superuser|is_staff|owner_id\s*==' .` (permission predicates; group by action and compare)
  - `rg -n -i 'timedelta\(days=7\)|date_trunc\(\s*["\x27]week|startOf\(\s*["\x27](week|isoWeek)|weekday\(\)' .` (competing "this week" definitions)
  - `rg -n -i -l 'net_?sales|revenue|gross_?sales' .` (every file that may decide what counts toward revenue, including ones that never call the shared function)
- **Safe when:** Only one implementation exists; or several exist and all are tested against the same canonical examples; or the implementations deliberately answer different questions and that difference is documented (for example, the background job is meant to be admin-only).
- **Proof of a bug:** One canonical input produces two answers. Example: a 100 sale plus a refund stored as a positive 20 with `type="refund"` gives 80 in the application and 120 in the report. Or a record owner who is not an admin is allowed by the API and refused by the job. Or one date falls in "this week" in one report and not in another.
- **Fix ladder:**
  - First: patch the lagging implementation (add the `CASE`), add a test, ship.
  - Durable: name the business concept (net sales, record-level permission, reporting week) and define what a correct answer looks like as a shared set of canonical examples (`NET_SALES_CASES = [([("sale", 100), ("refund", 20)], 80), ...]`) that the application code, the SQL and the warehouse transform are all tested against. Sometimes the mechanism is one shared function, a schema or contract tests instead.
  - Warning: do not build a grand canonical business-rules framework. The article explicitly avoids rearchitecting or microservices; a list of examples is enough.
- **Article:** Part 1, "The Bug Was Never the Bug".

## P2. A Price Is Not a Number
- **Assumption:** Two numbers that both describe a price (or an ID, or a time) are directly comparable even after the unit, namespace or timezone they came with has been dropped.
- **Smells:**
  - Functions that take bare amounts from different sources: `check_price(invoice_price=line.unit_price, supplier_price=item.price)` then `if invoice_price != supplier_price: flag_price_change()`.
  - Unit conversions scattered across importers, reports and margin code: `price * case_size`, `case_price / pack_size`, each slightly different.
  - Conversions that read the current pack size for an old transaction.
  - IDs compared across systems as if `customer 42` meant the same customer everywhere; times like `"09:00"` passed without a timezone.
- **Search:**
  - `rg -n '\w*(price|cost)\w*\s*[!=]=\s*\w*(price|cost)\w*' .` (direct price comparisons)
  - `rg -n '[*/]\s*[\w.]*(case_size|pack_size|units_per_\w+|pack_qty)\b' .` (scattered unit conversions; count how many exist)
  - `rg -n '\w*price\w*\s*:\s*(Decimal|float|int|number)\b' .` (prices typed as bare numbers at function boundaries, Python and TS)
  - `rg -n 'def \w+\([^)]*\b\w*_price\b[^)]*\b\w*_price\b' .` (functions that receive two prices and nothing else)
- **Safe when:** Both values are in the same unit by construction (same source, or one normalisation step upstream that is visible or enforced by type); the conversion uses the pack size that applied to that transaction; the IDs come from one namespace; the times carry or share a known timezone.
- **Proof of a bug:** A pair of inputs that mean the same thing produce a different result. Example: catalogue price 60 per case of 6, invoice 10 per bottle, and the code flags a price change. Or the pack size changed from 6 to 8 and an old invoice is reconverted with 8. Or a missing `case_size` silently produces a wrong or zero price.
- **Fix ladder:**
  - First: convert at the comparison (`invoice_price_per_case = invoice_price * case_size`) and ship it if customers are affected.
  - Durable: keep the unit attached to the amount, for example `Price(amount=Decimal("60"), per="case")`, so a comparison cannot happen until something explains how a case relates to a bottle. When the conversion cannot be established reliably, return "cannot determine" rather than inventing an answer. If the same conversion fix keeps appearing, look earlier in the data flow for where the unit was lost.
  - Warning: this does not mean wrapping every decimal in a complicated class; make explicit only the part of the model that matters here.
- **Article:** Part 2, "A Price Is Not a Number".

## P3. Matching Is a Decision, Not a Lookup
- **Assumption:** The highest-scoring (or first) candidate is good enough to act on.
- **Smells:**
  - `best = max(candidates, key=lambda c: c.score)` followed by `link(...)`, `merge(...)` or an automatic write.
  - `candidate = matches.first()` on a non-unique match query, discarding the fact that several rows matched.
  - A single fixed threshold, `if best.score >= 0.8:`, that ignores the gap to the runner-up and treats an uncalibrated score as a probability.
  - Functions named `find_*`, `match_*`, `resolve_*` that return one entity or `None` with no "ambiguous" outcome.
  - Fuzzy description similarity given the same authority as an exact same-supplier SKU; an LLM "likely the same company" flowing straight into a merge.
  - Identity searches filtered to active records (`Employee.objects.filter(active=True)`), so an inactive existing entity is missed and a duplicate is created.
- **Search:**
  - `rg -n 'max\([^)]*key\s*=[^)]*(score|similarity|confidence|rank)' .`
  - `rg -n -U 'filter\([^)]*(name|sku|email|description|external_id)[^)]*\)\s*\.first\(\)' .`
  - `rg -n '(score|similarity|confidence)\w*\s*>=?\s*0?\.\d+' .` (fixed thresholds)
  - `rg -n 'def (find|match|resolve)_\w+\(' .` (then check whether the return type can express ambiguity)
  - `rg -n -U '(active\s*=\s*True|is_deleted\s*=\s*False|is_active\s*=\s*True)[^)]*\b(sku|external_id|email|payroll_id)\b' .` (identity lookups that hide inactive records)
- **Safe when:** The key is a unique, authoritative identifier (external ID, same-supplier SKU) and uniqueness is enforced; the result only proposes and a person confirms before linking; the code has an explicit abstain path and checks the margin over the runner-up; identity search deliberately includes archived, inactive and deleted-but-recoverable records.
- **Proof of a bug:** Two plausible candidates with close scores (0.74 vs 0.72, or 0.91 vs 0.90) and the code auto-links the wrong one; or two rows satisfy the query and `.first()` picks one silently; or an inactive record with the same external ID exists and the importer creates a new one.
- **Fix ladder:**
  - First: stop auto-linking when the evidence is ambiguous; route those cases to review.
  - Durable: name the match decision. Return `MatchResult(status=EXACT | AMBIGUOUS | NO_MATCH, entity or candidates, evidence/reason)` and drive link, review or create from the status. Separate candidate search ("what might this be?") from decision policy ("what may we do with that evidence?"), so a better search model does not silently gain authority to merge. Keep evidence of why a match was made. Let identity checks see records that ordinary product behaviour hides.
  - Warnings: a threshold alone does not solve it; the enum is not the point, the ability to abstain is; a model can propose, the application decides what evidence is sufficient for an automatic action.
- **Article:** Part 3, "Matching Is a Decision, Not a Lookup".

## P4. Missing Does Not Mean Deleted
- **Assumption:** A record absent from a fetched result no longer exists, because the result is a complete snapshot; and a missing field means zero or empty.
- **Smells:**
  - Sync loops that delete what was not returned: `if local_file not in remote_files: delete_local_file(local_file)`.
  - Fetch functions that return only `list[RemoteFile]`, with nothing saying whether the list is complete, partial or a delta feed.
  - Safety patches that guess: `if remote_files: delete_missing_files()`, `if len(remote_files) > 100: ...`.
  - Defaults that erase "not supplied": `payload.get("tax_rate", 0)`, `response.get("items", [])`.
  - `None` from a relationship that could mean "has none", "not loaded", "archived" or "filtered by permissions", followed by `if customer.address is None: create_address()`.
  - A timeout turned into `sales = []` and displayed as "$0".
- **Search:**
  - `rg -n -i 'not in\s+[\w.]*(remote|incoming|fetched|upstream|response|api|external)\w*' .`
  - `rg -n -U -i 'exclude\([^)]*__in\s*=[^)]*\)\s*\.delete\(\)|DELETE\s+FROM[^;]*NOT\s+IN' .` (delete everything not in the received set)
  - `rg -n '\.get\(\s*["\x27]\w+["\x27]\s*,\s*(0|0\.0|\[\]|\{\}|""|False)\s*\)' .` (defaults that turn missing into a value)
  - `rg -n -U 'is None:\s*\n\s*[\w.]*create\w*\(' .` (absence treated as "never existed")
  - `rg -n 'if len\([\w.]+\)\s*[<>]=?\s*\d+' .` (magic-number completeness guards)
- **Safe when:** The source contractually returns a complete snapshot and the code verifies it (all pages fetched, no error, provider marks it complete) before inferring absence; the default has the same business meaning as absence and that is the documented contract; the `None` can only mean "has none" (relationship loaded, no permission or archive filtering).
- **Proof of a bug:** A response that succeeds technically but is incomplete (HTTP 200, valid JSON, 6,000 of 10,000 records; a failed second page; reduced permissions; a delta feed) causes local records to be deleted. Or a payload missing `tax_rate` is charged at 0. Or a timed-out fetch shows "Yesterday's sales: $0" instead of "unavailable".
- **Fix ladder:**
  - First: do not infer deletion when retrieval errored or pagination did not finish; remove defaults where absence is not zero.
  - Durable: name completeness. Return `FetchResult(records=..., completeness=COMPLETE | PARTIAL | UNKNOWN)` and make `COMPLETE` an explicit precondition for deleting missing records. A partial result still updates what it received; it just cannot say anything about what was absent. Keep "empty" and "unavailable" as different results all the way to the display.
  - Warning: magic thresholds (`if remote_files`, `len(...) > 100`) replace a semantic question with a guess.
- **Article:** Part 4, "Missing Does Not Mean Deleted".

## P5. Historical Data Shouldn't Change When Today Changes
- **Assumption:** The current state of referenced data (a product's price, a configured rate) remains a valid explanation of a past event.
- **Smells:**
  - Historical totals computed from the live reference: `order_line.quantity * product.current_price`.
  - Historical calculations reading current configuration: `order.subtotal * settings.current_tax_rate`; also commission rates, currency conversion rules, business timezone, pricing tiers, eligibility thresholds, surcharges.
  - Event rows that store only a foreign key and quantity, with no price, unit, currency or tax treatment.
  - Report SQL joining past transactions to current product or rate tables.
  - Corrections made by editing reference data instead of recording a correction on the event.
- **Search:**
  - `rg -n '(quantity|qty)\w*\s*\*\s*([\w.]*\.)?(product|item|supplier)\w*\.(current_)?(price|cost|rate)\b' .`
  - `rg -n '\.(product|item)\.(current_)?(price|cost|unit_price)\b' .` (event code reaching through to live prices)
  - `rg -n -i 'settings\.\w*(rate|commission|threshold|surcharge|timezone)|current_\w*rate|rates\.current\b' .`
  - `rg -n -i 'rate_at\(|effective_(from|date|at)|valid_(from|to)' .` (whether effective-dated history exists to use instead)
- **Safe when:** The fact is stored on the event when it happens (`order_line.unit_price`); or the value is resolved for the event's date (`tax_rates.rate_at(order.ordered_at)`); or the calculation is genuinely about now (a quote, a forecast); or the referenced data is immutable by design.
- **Proof of a bug:** Change the referenced value (price 10 to 12, tax 15% to 17%) and recompute an old order or report. If the historical total changes although nothing about the event changed, the record depends on today.
- **Fix ladder:**
  - First: store the agreed value on the event (`unit_price` on the order line) and compute history from it.
  - Durable: decide which facts determined the event (for a purchase: quantity, unit, unit price, currency, tax treatment, supplier identity, ordered_at) and either store them on the event or resolve the historically effective version. Model corrections explicitly: original, corrected value, reason, who, when; or original event plus correction event.
  - Warning: do not snapshot the whole related object (supplier phone number, marketing description). History is correctable; it just must not change implicitly because unrelated current data changed.
- **Article:** Part 5, "Historical Data Shouldn't Change When Today Changes".

## P6. Delete Is a Business Operation
- **Assumption:** Removing the persisted record (or setting a deleted flag) is equivalent to ending the business entity.
- **Smells:**
  - `customer.delete()` or `Account.objects.filter(id__in=ids).delete()` on an important entity in a bulk, admin, API or sync path that bypasses the named transition (`close_account`) the main UI uses.
  - `DELETE FROM customer WHERE ...` on business tables.
  - A soft-delete boolean (`is_deleted=True`) whose meaning lives in `filter(is_deleted=False)` repeated across callers.
  - `pre_delete` or `post_delete` receivers that revoke tokens, cancel jobs or call external services.
  - A deactivate operation with no restore designed beside it, or a restore that only flips one flag.
  - Identity lookups limited to active rows: `Product.objects.filter(active=True, supplier_sku=incoming.sku).first()`.
- **Search:**
  - `rg -n -i '\b\w*(account|customer|workspace|supplier|vendor|product|subscription|organization|user)s?\w*\.delete\(\)' .`
  - `rg -n -U 'filter\([^)]*\)\s*\.delete\(\)' .` (bulk deletes that skip per-entity transitions)
  - `rg -n -i 'DELETE\s+FROM\s+\w+' .`
  - `rg -n '(pre|post)_delete' .` (invisible business side effects on persistence)
  - `rg -n 'def (close|deactivate|archive|disable)_\w+|def (restore|reactivate|reopen|enable)_\w+' .` (check each transition has its inverse and that both agree on what they own)
- **Safe when:** The row is pure storage (cache row, temporary import record) with no credentials, jobs, integrations or history attached; or every path that ends the entity calls the same named transition; or soft-delete filtering is centralised and the lifecycle state is defined in one place.
- **Proof of a bug:** A second path (bulk action, admin tool, API, cleanup job) removes or flags the entity, and afterwards its API tokens still work, scheduled jobs still run, an integration is still connected, or history references are broken. Or `restore` after `close` leaves orders or integrations in a state nobody chose. Or the importer creates a duplicate of a discontinued product.
- **Fix ladder:**
  - First: route the bypassing path through the existing transition function.
  - Durable: name the transition after what happens (`close_workspace(workspace, actor)`) and make it the one place that defines what must become true; make every path go through it. Separate close (stop activity, revoke access, preserve history, allow restore) from purge (remove data after retention). Design restore at the same time as the transition. Use a status enum only where the business really distinguishes the states.
  - Warnings: soft delete records a state but does not define what it means; avoid making `.delete()` secretly run a workflow through ORM signals; the point is not a giant state machine.
- **Article:** Part 6, "Delete Is a Business Operation".

## P7. Empty Is Not Permission to Destroy Everything
- **Assumption:** A collection submitted by a client is a complete, current and authoritative description of the desired state, so anything not in it may be removed.
- **Smells:**
  - Replace-all handlers: `add_missing_members(project, ids); remove_absent_members(project, ids)`; Django `project.members.set(ids)`.
  - Destructive diffs fed by a default: `members = payload.get("members", [])`, which turns "not provided" into "make it empty".
  - Full-list `PUT` from a UI that loaded only one page or a permission-filtered subset.
  - No revision, version or ETag on destructive replacement.
  - Guards that block legitimate use: `if not submitted_members: return`, or `if len(existing) > 10 and not submitted: reject()`.
- **Search:**
  - `rg -n '\.set\(\s*[\w.]*(ids|members|items|tags|users)\w*\s*\)' .` (M2M replace)
  - `rg -n '\.get\(\s*["\x27]\w+["\x27]\s*,\s*\[\]\s*\)' .` (omitted collection becomes empty)
  - `rg -n -i 'def \w*(remove|delete)_(absent|missing|stale|removed)\w*|def \w*replace_\w+' .`
  - `rg -n 'method:\s*["\x27]PUT["\x27]|axios\.put\(|\.put\(' -g '*.{js,ts,tsx}' .` (then check whether the body is the full list the UI happened to load)
  - `rg -n -i 'expected_(revision|version)|If-Match|etag' .` (whether stale replacement is detectable at all)
- **Safe when:** Omitted, empty and null are deliberately different (for example omitted leaves membership unchanged, empty replaces with nothing, null is invalid); replacement is an explicit operation with an expected revision that the server checks; the client provably held the complete set; or the API is incremental (add one, remove one).
- **Proof of a bug:** Submitting `{}`, `{"members": []}`, a first-page subset or a stale revision removes existing rows. Example: a project has 200 members, the UI loaded 20, a save removes 180; or a frontend bug sends an empty list on an unchanged form and all ten members are removed.
- **Fix ladder:**
  - First: stop defaulting a missing collection to `[]`; treat omitted as "leave unchanged".
  - Durable: name the authority to replace. Make replacement an explicit command carrying the version the caller saw (`{"operation": "replace_members", "expected_revision": 27, "members": []}`, or `ReplaceMembers(project_id, expected_revision, members)`), rejecting stale writes. For ordinary editing, prefer incremental commands (`POST /projects/42/members`, `DELETE /projects/42/members/18`) so an empty list has no destructive power.
  - Warnings: `if not submitted: return` also blocks the user who really wants zero; thresholds reduce blast radius but do not express intent; `PUT` and `PATCH` describe what the caller wants, not that it knows enough.
- **Article:** Part 7, "Empty Is Not Permission to Destroy Everything".

## P8. A Retry Is a Business Event Too
- **Assumption:** A failed or timed-out response means the operation did not happen, so running it again continues the same business operation.
- **Smells:**
  - `try: charge_customer() except Timeout: charge_customer()`; retry decorators or task `autoretry_for` around charges, order creation, invoices, shipments or emails.
  - Queue, webhook and worker handlers that create records with no operation key (`create_invoice(); commit(); ack()`), relying on the transaction for safety.
  - Duplicate detection by payload: `if recent_order_exists(customer=..., amount=..., items=...): return existing_order`.
  - Idempotency reduced to `if idempotency_key_exists(key): return`, with no in-progress state or stored result.
  - Retrying every failure, including 401, invalid input or a disabled account.
- **Search:**
  - `rg -n '@retry|autoretry_for|max_retries|retry_backoff|\.retry\(|backoff\.' .`
  - `rg -n -U 'except\s+\(?[\w.]*(Timeout|ConnectionError|RequestException|TransportError)[^:]*:\s*\n\s*(return\s+)?[\w.]+\(' .` (repeat-the-call-on-failure)
  - `rg -n -i 'def \w*(webhook|handle_message|consume|on_message|process_event)\w*\(' .` (redelivery entry points; check each for an operation ID)
  - `rg -n -i 'idempoten|operation_id|request_id|dedup' .` (where operation identity exists, and where creates have none)
  - `rg -n -i 'def \w*(recent|duplicate)_\w*exists\w*\(' .` (payload-based deduplication)
- **Safe when:** The operation is naturally idempotent (sets a value, upsert keyed by a stable ID); a stable operation ID travels with every attempt and is stored with status and result; repetition is legitimately a new event (a view count, a second share purchase the user meant); or the repeated side effect is tolerable (a duplicate debug log).
- **Proof of a bug:** An attempt that commits and then loses its response, or a worker that crashes after commit and before acknowledging, followed by a retry or redelivery, produces two charges, orders, invoices or shipments. Or a customer's genuine second identical order is suppressed by payload dedupe. Or a 401 is retried indefinitely.
- **Fix ladder:**
  - First: carry a client-generated operation ID through retries and return the stored result for a repeat; stop retrying failures that need something else to change first.
  - Durable: name the business operation. Keep an operation record (`Operation(id="checkout-8F31", status=IN_PROGRESS | COMPLETED | FAILED_RETRYABLE, result_id=...)`) so a retry returns the previous result, waits on an in-progress one, or continues a safely failed one; decide repetition semantics per external side effect; design for "may execute more than once, business effect stays correct" rather than exactly-once.
  - Warnings: same payload is not the same operation, and a new intent needs a new ID; a transaction gives atomicity, not idempotency; disabling the button only stops double clicks; the retry policy needs only "retry may succeed" versus "something else must change first", not an elaborate taxonomy.
- **Article:** Part 8, "A Retry Is a Business Event Too".

## P9. The Database Knows Things Your Python Doesn't
- **Assumption:** A data invariant (one membership per user and organization, one active profile, non-negative quantity, end after start) holds because every writer follows the same application check.
- **Smells:**
  - `Model.objects.get(customer=..., active=True)` assuming exactly one row where nothing enforces it; `MultipleObjectsReturned` handled by picking one.
  - Check-then-insert: `if not Membership.objects.filter(...).exists(): Membership.objects.create(...)`, sometimes wrapped in `transaction.atomic()` as if that fixed the race.
  - `get_or_create` on fields that have no unique constraint.
  - Range or sign rules (`quantity >= 0`, `end_time > start_time`) enforced only in forms or serializers.
- **Search:**
  - `rg -n -U 'if not [^\n]*\.exists\(\)\s*:\s*\n\s*[^\n]*\.create\(' .`
  - `rg -n 'get_or_create\(|update_or_create\(' .` (compare lookup fields against the model's constraints)
  - `rg -n 'MultipleObjectsReturned' .`
  - `rg -n -U '\.objects\.get\([^)]*(active|is_active|status)\s*=' .` (single-row assumptions on lifecycle-filtered sets)
  - `rg -n 'UniqueConstraint|unique_together|CheckConstraint|unique=True|UNIQUE|CHECK\s*\(' .` (what the schema actually enforces, to diff against the above)
- **Safe when:** A database constraint (unique, partial unique, check) backs the rule and the code turns the resulting integrity error into a useful outcome; the lookup is on a primary key or unique column; or multiplicity is legitimate and the code is written for many rows.
- **Proof of a bug:** Two concurrent requests or workers both pass the existence check and both insert, leaving duplicate rows (reproduce with two transactions). Or a script, admin tool or importer writes a row the Python check would have rejected. Or production data makes `.get()` raise `MultipleObjectsReturned`.
- **Fix ladder:**
  - First: handle the duplicate or multiple-row case where it surfaces; keep application validation for fast, readable errors ("That username is already in use").
  - Durable: name the invariant ("a user belongs to an organization at most once") and enforce it in the schema (`UNIQUE (user_id, organization_id)`, a partial unique index for "one active", `CHECK (quantity >= 0)`). Sequence: inspect existing data, understand violations, repair or classify them, prevent new ones, then add the constraint.
  - Warnings: first check the invariant is real; several credentials for one provider may be legitimate, and then the `.get()` is the bug. Identify the right key (supplier + SKU + commercial unit, not SKU alone). A transaction alone does not prevent the race. Workflows, approvals, external-state rules and identity decisions do not belong in SQL.
- **Article:** Part 9, "The Database Knows Things Your Python Doesn't".

## P10. Optional Somewhere, Required Here
- **Assumption:** A field the storage model allows to be null will be present when this operation runs; or, the reverse, a value nullable in storage is optional for every operation.
- **Smells:**
  - Deep traversal inside an operation: `create_label(postcode=order.customer.delivery_address.postcode)`.
  - Silent null guards in workflows: `if order.customer.delivery_address is None: return`, turning a visible failure into a silent business failure.
  - Cascading guards: `if invoice.supplier: ... if invoice.supplier.account: ... if invoice.supplier.account.currency:`.
  - The same `if account.currency is None` check repeated throughout one workflow.
  - Persistence models passed deep into integrations (`ship(order)`) instead of a validated request; JS/TS optional chains like `a?.b?.c?.d` in code that requires the value.
  - Queued work that assumes the state it was queued with still exists.
- **Search:**
  - `rg -n -U 'if [\w.]+ is None:\s*\n\s*return\s*(None)?\s*$' .` (silent early returns)
  - `rg -n -U 'if [\w.]+:\s*\n(\s+[^\n]*\n){0,3}?\s+if [\w.]+\.[\w.]+:' .` (cascading truthiness guards)
  - `rg -n '\b\w+\.\w+\.\w+\.\w+\.\w+\b' -g '*.py' .` (deep attribute chains through nullable relations)
  - `rg -n '\?\.\w+\?\.\w+\?\.' -g '*.{js,ts,tsx}' .`
- **Safe when:** Absence is a legitimate branch by design (`if user.avatar is not None: display(user.avatar)`); the operation's entry point validates its preconditions and builds a stronger input; a guard that skips work also records a visible state the product can show.
- **Proof of a bug:** A record in a storable but not-ready state (customer with no delivery address, employee without bank account, invoice without accounting mapping) reaches the operation and either crashes midway with `'NoneType' object has no attribute ...` or returns silently, leaving an order that never ships with nothing recording why. For delayed work: data changes between enqueue and run and the worker fails arbitrarily.
- **Fix ladder:**
  - First: fail explicitly at the operation boundary (`raise OrderNotReady("Delivery address is required")`) rather than deep in execution or silently.
  - Durable: resolve optionality at the boundary into a stronger input (`prepare_shipment(order) -> ShipmentRequest`, `PayrollEmployee(...)`), so code inside the operation can rely on it. Make missing prerequisites a visible business state (`READY_FOR_EXPORT` vs `NEEDS_ACCOUNTING_MAPPING`). Give delayed work a stale-state policy: required data gone, cancel safely; changed, rebuild the request; already done, no-op.
  - Warnings: the persistence model can stay permissive; do not make every nullable column `NOT NULL`. Do not create a class per state combination (`CustomerWithAddressAndPaymentMethod`); build stronger inputs around important operations only.
- **Article:** Part 10, "Optional Somewhere, Required Here".

## P11. Success, Empty, Partial and Failed Are Different Things
- **Assumption:** An empty collection (or `None`) returned from another system means there is genuinely nothing.
- **Smells:**
  - Adapters that swallow failure: `try: return fetch_all_orders(...) except HTTPError: return []`; `except Exception: return []`; JS `.catch(() => [])`.
  - Integration functions typed `-> list[Order]` with no status or completeness.
  - Paginated fetches that stop on a failed page and return what they have as if complete.
  - Raw provider errors (401, 429, 502, `ReadTimeout`, `JSONDecodeError`) caught and interpreted separately in every caller.
  - Totals computed straight from the result and displayed as "$0".
- **Search:**
  - `rg -n -U 'except[^:\n]*:\s*\n\s*return\s+(\[\]|None|\{\}|0)\s*$' .`
  - `rg -n '\.catch\(\s*\(?\w*\)?\s*=>\s*(\[\]|null|\{\}|0|undefined)\s*\)' -g '*.{js,ts,tsx}' .`
  - `rg -n -U 'except[^:\n]*:\s*\n(\s+[^\n]*\n){0,2}?\s+break\b' .` (pagination loops that stop on error)
  - `rg -n 'status_code\s*==\s*(401|403|429|5\d\d)|\.status\s*===?\s*(401|403|429)' .` (protocol errors interpreted outside the integration boundary)
- **Safe when:** The function does not cross a system boundary and empty has one meaning; the failure is converted into a status the caller sees and acts on; partial data is used only for display and is labelled as partial.
- **Proof of a bug:** Force the integration to fail (expired token, 5xx on page 13 of 20, timeout) and show the caller does the same thing it does for a genuine empty result: shows "$0", marks the sync successful, or reconciles deletions against 1,200 of the records.
- **Fix ladder:**
  - First: stop swallowing the error and let callers see that retrieval failed.
  - Durable: name the outcome and its completeness at the boundary: `FetchResult(status=SUCCESS | REAUTH_REQUIRED | RETRYABLE_FAILURE ..., completeness=COMPLETE | PARTIAL | UNKNOWN, records=...)`. Map provider errors to application states close to the integration (`401` to `REAUTH_REQUIRED`, `429` to `RATE_LIMITED`, `5xx` to `RETRYABLE_FAILURE`). Where data arrives late, carry a provisional marker such as `finalized_through`. Expose states for monitoring ("integrations requiring reauthentication: 37").
  - Warnings: raising the raw exception only moves the problem to every caller; do not mirror the provider's error catalogue in an enum. Keep only categories that change behaviour (for example SUCCESS, RETRYABLE_FAILURE, REQUIRES_INTERVENTION, INVALID_REQUEST, with completeness separate).
- **Article:** Part 11, "Success, Empty, Partial and Failed Are Different Things".

## P12. Performance Is a Correctness Property
- **Assumption:** The input will stay small enough for this implementation to work.
- **Smells:**
  - Loops over querysets that touch relations: `for order in Order.objects.all(): order.customer.name` without `select_related` or `prefetch_related` (1 + N queries).
  - Whole datasets materialised: `list(Store.objects.all())`, `rows = [serialize(o) for o in orders]; "\n".join(rows)`.
  - Interactive requests doing work proportional to all stores or all history; jobs moved to a queue that still load everything.
  - Only the first page fetched (`api.fetch(page=1)`); silent truncation (`records[:1000]`).
  - One network request or query per row.
- **Search:**
  - `rg -n 'list\(\s*\w+\.objects\.(all|filter)\(' .`
  - `rg -n -U 'for \w+ in [^\n]*:\s*\n(\s+[^\n]*\n){0,5}?\s+[^\n]*(requests\.(get|post)|fetch\(|\.objects\.get\(|\.objects\.filter\()' .` (per-row calls and queries)
  - `rg -n -i '\[:\s*\d{3,}\s*\]|LIMIT\s+\d{3,}' .` (hard caps that may silently drop data)
  - `rg -n '\bpage\s*=\s*1\b|["\x27]page["\x27]\s*:\s*1\b' .` (single-page fetches; check for a loop until exhausted)
  - `rg -n 'assertNumQueries|assert_num_queries|django_assert_num_queries' .` (where query budgets exist, and which important endpoints lack one)
- **Safe when:** The natural input is bounded by the domain and stays bounded at 10x or 100x; the query count is constant with row count (eager loading, verified by a query-count test at more than one size); exports stream in chunks (`iterator(chunk_size=1000)`); pagination loops until done; the operation gets proportionally slower but remains safely bounded.
- **Proof of a bug:** Run the operation at 10, 100 and 1,000 records and show queries, memory or external calls growing per record (8, 98, 998); or show a dataset larger than the page size or slice yields an incomplete, therefore wrong, result; or a realistic production size exceeds the request timeout or worker memory.
- **Fix ladder:**
  - First: eager-load relations, iterate in chunks, follow pagination to the end, move oversized work out of the request.
  - Durable: make growth part of the operation's contract ("query count stays roughly constant as rows grow", "export does not materialise everything in memory", "this request does not do work proportional to the whole customer history") and test the shape with query budgets at several sizes, plus medium regression fixtures and occasional production-scale benchmarks. Distinguish performance targets (p95 latency) from safety bounds (memory must not grow without bound).
  - Warnings: moving work to a queue does not change how it scales; do not turn every function into a benchmark. Ask what happens at 10x or 100x and add budgets only where growth can make an important operation fail.
- **Article:** Part 12, "Performance Is a Correctness Property".

## P13. Your Frontend Has a Lifecycle Even If You Didn't Design One
- **Assumption:** Page JavaScript runs once on a fresh document, and the browser cleans up handlers, timers and globals on navigation.
- **Smells:**
  - Partial navigation (fetch a fragment and swap the DOM) combined with page scripts written for full reloads.
  - Top-level `const`/`let`/`class` in page or inline scripts that re-execute: "Identifier has already been declared".
  - `addEventListener` with no matching `removeEventListener`; one click now calls `save()` twice.
  - `setInterval`, charts, editors, date pickers, websocket subscriptions, `MutationObserver` with no destroy path.
  - Defensive globals: `if (window.STATUS_OPEN === undefined)`, `if (!window.jQuery) loadJQuery()`.
  - Implicit dependencies on whatever an earlier page loaded (`isMobileDevice()` from `common.js`), so Home to Orders works and Dashboard to Orders fails.
- **Search:**
  - `rg -n 'addEventListener\(|removeEventListener\(|\.on\(\s*["\x27]\w+' -g '*.{js,ts,html}' .` (compare attaches against detaches per file)
  - `rg -n 'setInterval\(|new MutationObserver|new WebSocket|new Chart\(|\.subscribe\(' -g '*.{js,ts,html}' .` (acquired resources; look for their release)
  - `rg -n 'window\.\w+\s*===?\s*undefined|typeof\s+window\.\w+|!\s*window\.\w+' -g '*.{js,ts,html}' .`
  - `rg -n -U '<script[^>]*>\s*(const|let|class)\s' -g '*.html' .` (top-level declarations in inline scripts)
  - `rg -n 'innerHTML\s*=|replaceChildren\(|htmx:afterSwap|turbo:load|pjax' -g '*.{js,ts,html}' .` (where the runtime survives navigation)
- **Safe when:** Navigation always replaces the whole document; or each page has a mount that returns a cleanup function the navigation layer calls; initialisation is idempotent; dependencies are imported explicitly rather than inherited from script history.
- **Proof of a bug:** Navigate A to B to A without a full reload, then act: a redeclaration error, a duplicate request for one click (an order created or a card charged twice), a timer still firing for a page that is gone, or a missing global that depends on which route was used to arrive.
- **Fix ladder:**
  - First: make the failing page's initialisation safe to run twice and release what it attached.
  - Durable: name the page lifecycle. `mountOrderPage(root)` sets up handlers, timers and widgets and returns a cleanup; the navigation layer calls the previous cleanup before mounting the next page. Make dependencies explicit (`import { isMobileDevice } from "./device.js"`, or a `registerPage("orders", { dependencies: [...], mount })` registry in legacy code). Test navigation sequences: open, leave, return, click, assert one request; repeat. Introduce this incrementally, starting with pages that already fail.
  - Warnings: defensive globals spread and reconstruct state rather than owning it; a SPA rewrite is not required, and React or Vue can leak subscriptions and stale state too.
- **Article:** Part 13, "Your Frontend Has a Lifecycle Even If You Didn't Design One".

## P14. Fixing the Writer Doesn't Fix the Data
- **Assumption:** Once the code that produced bad data is fixed, production is healthy again.
- **Smells:**
  - A bug fix to a writer (importer, matcher, retry handler, lifecycle transition) with no query for state the old code already created.
  - Intended invariants that no code checks ("one external identity maps to at most one active customer").
  - Derived tables or projections with no known source, owner, rebuild path or freshness signal.
  - One-off `RunPython` cleanups with no ongoing check that the invariant still holds.
  - Automatic repair that deletes the "newer", "emptier" or "less connected" duplicate.
- **Search:**
  - `rg -n -U 'annotate\([^)]*Count\([^)]*\)[^)]*\)\s*\.filter\([^)]*__gt\s*=\s*1' .` (existing duplicate scans; their absence for a known invariant is the signal)
  - `rg -n -i 'def (check|scan|detect|find)_\w*(duplicate|orphan|invalid|violation|inconsisten)\w*' .`
  - `rg -n 'RunPython\(' .` (one-off repairs; check whether a recurring check exists for the same invariant)
  - `rg -n -i 'def (rebuild|recompute|backfill|refresh)_\w+' .` (rebuild paths for derived state)
- **Safe when:** The bug could not persist state (read-only or display path); or affected records were found, repaired and the invariant is verified to hold; or the affected data is derived and is rebuilt from its source of truth.
- **Proof of a bug:** An invariant query against current data returns violations created before the fix (two active customers with external ID `C-918`, closed parents with active children, duplicate invoices from earlier retries), or new symptoms after the fix trace back to rows the old code wrote.
- **Fix ladder:**
  - First: a one-off repair (for example a `RunPython` migration) when the affected state is well understood and the repair is deterministic.
  - Durable: name the invariant production should satisfy, scan for violations, diagnose, repair deliberately, then prevent recurrence (a constraint once violations are resolved) and keep a lightweight periodic check. Add to every data-writing bug fix the question "what state could the old code already have created?". Give derived state a source, owner, rebuild path and freshness signal so repair is a rebuild.
  - Warnings: production may show the invariant is wrong (400 violations may mean several mappings are legitimate); automate detection earlier than repair; merging two customer identities needs business interpretation, not automatic deletion.
- **Article:** Part 14, "Fixing the Writer Doesn't Fix the Data".

## P15. Why a Rewrite Would Recreate the Same Bugs
- **Assumption:** The bugs lived in the old code's structure, so a cleaner implementation will not have them.
- **Smells:**
  - New code reproducing old shapes inside clean modules: `if invoice.price != product.price`, a `ProductRemoved` event emitted from absence in a sync response, `price: Decimal` at a new boundary, an integration returning `list[Product]`.
  - Legacy heuristics deleted without understanding the lesson they encode: `if len(results) < expected_minimum: don't reconcile deletions`.
  - Ported tests tied to the old implementation (`assert calculate_refund(example) == 80`) and no invariant tests.
  - Two services each defining a shared concept ("active customer" as logged in within 30 days vs has an active subscription).
  - Many semantic boundaries (pricing, matching, dates, permissions, integrations) changed at once with no old-versus-new comparison.
- **Search:** Run the searches from P2, P3, P4, P8 and P11 against the new code; then:
  - `rg -n '\w*(price|amount|cost)\w*\s*:\s*(Decimal|float|number)\b' .` (bare amounts at new boundaries)
  - `rg -n -e '->\s*(list|List)\[\w+\]' .` (integration results with no completeness)
  - `rg -n 'len\([\w.]+\)\s*<\s*[\w.]*(min|expected|threshold)\w*' .` (legacy negative knowledge worth understanding before removal)
  - `rg -n -i 'def \w*is_active\w*\(|def \w*active_\w+\(|is_active\s*=' .` (competing definitions of the same concept)
- **Safe when:** The rewrite enforces named invariants with tests that are independent of the new architecture; each legacy heuristic is replaced by the rule it stood for; semantic changes go through one explicit boundary at a time with old and new compared.
- **Proof of a bug:** An invariant test that should hold in any implementation fails against the new code (a partial catalogue snapshot removes products; the same operation ID creates a second shipment; ambiguous identity is accepted). Or comparing old and new through a canonical boundary shows a disagreement nobody chose. Or removing an old guard reproduces the incident it prevented.
- **Fix ladder:**
  - First: port the knowledge, not the heuristic: `if snapshot.completeness == COMPLETE: reconcile_deletions()` instead of the minimum-count check.
  - Durable: before rewriting, write the assumptions the workflow relies on and the reality production showed; turn each into an invariant ("a finalized order retains its agreed price", "a partial supplier response cannot imply deletion"); test them independently of framework and services; use the rewrite to strengthen boundaries (`UnitPrice(amount, currency, unit)`, `CatalogSnapshot(records, completeness)`); introduce one semantic boundary at a time and compare old and new through it.
  - Warnings: neither preserve legacy behaviour blindly nor discard it; clean layering does not create semantic agreement; "the code will be cleaner" is not a reason.
- **Article:** Part 15, "Why a Rewrite Would Recreate the Same Bugs".

## P16. Most Production Bugs Are Failed Assumptions
- **Assumption:** A production bug is local to the line that failed, so fixing that line and adding a test for that incident is the whole job.
- **Smells:**
  - Local patches that fix one manifestation: `invoice_price *= 6`.
  - Regression tests named after incidents ("this grapefruit-soda match must not choose Product B") rather than the rule ("ambiguous matches cannot auto-link").
  - The canonical shapes from earlier parts: `best = max(candidates, key=score); link(best)`, `if local.id not in remote_ids: delete(local)`, `try: charge_customer() except Timeout: charge_customer()`.
  - Rich states collapsed into simple representations: `[]` for empty, failed, partial and unauthorised; `match` for exact and weak inference; `deleted` for inactive, closed and purged; `price = 10` with no unit, currency or date.
- **Search:** This part is a review method more than a code shape. After fixing a bug, search for the same assumption elsewhere, for example:
  - `rg -n '\w*(price|cost|qty|quantity)\w*\s*[*/]=\s*\d+\b' .` (local magic-number corrections)
  - `rg -n -U 'except\s+[\w.]*Timeout\w*\s*:\s*\n\s*(return\s+)?[\w.]+\(' .` (retry the same call on timeout)
  - `rg -n -F '<shape of the line you just fixed>' .` (siblings of the fixed line; use the fixed expression, not the function name)
- **Safe when:** The assumption rarely fails, fails loudly and is cheap when it does (low frequency of violation x cost of failure x difficulty of detecting it); a test or assertion is then enough.
- **Proof of a bug:** Finish "the code worked as long as we assumed that..." for the incident, then show a second site relying on the same assumption and the input that breaks it there.
- **Fix ladder:**
  - First: fix the line and add the regression test.
  - Durable: write the test at the level of the lesson ("partial snapshots cannot imply deletion", "the same operation ID cannot create a second shipment") and make the assumption executable by the cheapest fitting mechanism: one regression test, one constraint, one explicit state, or one stronger function boundary (`Snapshot(records, completeness=COMPLETE)`, `Quantity(amount, unit)`, stable operation ID, dispatch precondition). Review bugs with: what happened, what assumption allowed it, where else we rely on it, cheapest way to make it explicit.
  - Warning: do not turn every assumption into a type, enum, service or state machine; remediation should follow risk, not how interesting the architecture could become.
- **Article:** Part 16, "Most Production Bugs Are Failed Assumptions".

## P17. Concurrency Is a Business Rule
- **Assumption:** Nothing changes between this code's read and its write.
- **Smells:**
  - Full-record saves from an edit form or worker (`instance.save()` of every field, `PUT` of the whole object) that restore fields another user changed.
  - Check-then-act on scarce resources: `if stock.available >= 1: create_order(); stock.available -= 1`.
  - Status transitions that set a new status without conditioning on the starting status or a version.
  - Conflicts retried automatically: `except Conflict: reload(); retry()`.
  - `select_for_update` used everywhere by reflex, or no version field anywhere.
- **Search:**
  - `rg -n -U 'if [\w.]+\s*>=?\s*[\w.]+\s*:\s*\n(\s+[^\n]*\n){0,4}?\s+[\w.]+\s*-=\s*' .` (check then decrement)
  - `rg -n -U '\.status\s*=\s*[^\n]+\n\s*[\w.]+\.save\(\s*\)' .` (read-modify-save transitions)
  - `rg -n '\.save\(\s*\)' -g '*.py' .` (whole-row saves; prefer files with edit views or workers, and check for `update_fields`)
  - `rg -n -U 'except\s+[\w.]*Conflict\w*[^:]*:\s*\n(\s+[^\n]*\n){0,3}?\s+[^\n]*retry' .`
  - `rg -n -i 'select_for_update|F\(\s*["\x27]\w+["\x27]\s*\)|expected_version|If-Match|version\s*=\s*F\(' .` (what concurrency control exists)
- **Safe when:** The record has one writer; last writer wins is a deliberate policy (low-value preferences); the check and change are one atomic conditional statement (`UPDATE inventory SET available = available - 1 WHERE id = 42 AND available > 0`, a version or status predicate) and zero rows updated is handled as a conflict; only changed fields are sent and same-field collisions are acceptable.
- **Proof of a bug:** Interleave two actors that both read the same state and both write. Alice's status change is reverted by Bob's stale full-record save; two orders are created for one item; one worker approves and another cancels the same pending invoice and both succeed; or an automatic conflict retry approves something another user deliberately cancelled.
- **Fix ladder:**
  - First: send only changed fields; make check-and-write a single conditional update.
  - Durable: decide the concurrency policy per operation (last writer wins, reject stale writes, merge independent fields, serialize scarce resources) and enforce it. For editing, optimistic versions (`expected_version`, `UPDATE ... WHERE version = 14`) with `CONFLICT` as a business outcome the user can act on ("This task changed while you were editing it"). For transitions, condition on the starting state. Pair with idempotency where retries can run concurrently.
  - Warnings: locks are one tool, not the rule (deadlocks, long waits, poor throughput); do not automatically retry conflicts, because a conflict often means "reconsider the decision", not "try harder".
- **Article:** Part 17, "Concurrency Is a Business Rule".

## P18. Scope Is Part of the Meaning
- **Assumption:** An identifier or rule means the same thing wherever it is used, or the ambient "current" tenant, office or location is the scope the operation belongs to.
- **Smells:**
  - Local identifiers looked up without their universe: `Product.objects.get(sku="12345")`, `find_supplier_item(sku)`, `get_product(product_id)`.
  - Tenant-owned records fetched by ID alone and checked afterwards: `Invoice.objects.get(id=invoice_id)` then a separate membership check.
  - Business helpers that reach for ambient state: `get_expense_policy()` reading `current_office()`, `current_company()`, `current_country()`, especially from batch jobs.
  - UI convenience fallbacks in core logic: `organization = organization or user.default_organization`, `location = location or current_location()`.
  - Copying between scopes as `clone_everything(product)`, carrying POS mappings, tax configuration or stock settings into a branch where they do not apply.
  - A giant `context` parameter that hides which scope a function depends on.
- **Search:**
  - `rg -n '\.objects\.get\(\s*(id|pk)\s*=\s*[\w.]+\s*\)' .` (by-ID lookups with no tenant or owner in the query)
  - `rg -n '\.objects\.(get|filter)\(\s*(sku|code|number|name|username|email|invoice_number)\w*\s*=' .` (local identifiers without their scope)
  - `rg -n 'current_\w+\(\)|get_current_\w+\(|request\.session\[' .` (ambient scope; flag uses outside views and templates)
  - `rg -n '\bor\s+[\w.]*(default_\w+|current_\w+)' .` (fallback to session or default scope)
  - `rg -n -i 'def (copy|clone|duplicate)_\w+\(' .` (cross-scope copies; check each relationship's policy)
- **Safe when:** The identifier is unique across every scope it is used in, or scope participates in the lookup itself (`Invoice.objects.get(id=invoice_id, organization_id=current_organization.id)`, a scoped manager); ambient scope is used only near the UI for preselection; core operations receive scope from the entity they act on (`office=expense.office`).
- **Proof of a bug:** Two scopes share a local identifier (Supplier A and Supplier B both use SKU 12345) and the lookup returns the other one's row; a company-wide job evaluates a New York expense with London's policy; a user in one tenant retrieves another tenant's invoice by ID; a copied product keeps a POS mapping that is wrong in the target branch.
- **Fix ladder:**
  - First: pass the owning scope explicitly (`get_expense_policy(office=expense.office)`, `find_supplier_item(supplier_id=..., sku=...)`) and add the tenant filter to the lookup.
  - Durable: treat scope as part of identity (supplier + SKU, employee number within company) and make scope that correctness depends on hard to forget in retrieval. Pass the scope a rule depends on (`calculate_refund(order, jurisdiction=order.jurisdiction)`, or a small `RefundContext(legal_entity, jurisdiction, currency)`). UI may infer scope for convenience; core operations receive it. Copying between scopes is translation with a per-relationship policy: preserve, transform, drop, recompute.
  - Warnings: global IDs answer "which row?", not "is this row meaningful here?"; do not hide dependencies in a giant context object.
- **Article:** Part 18, "Scope Is Part of the Meaning".

## Cross-cutting signals
- **One business rule, several implementations that can drift:** application vs SQL vs warehouse, scattered unit conversions, `filter(is_deleted=False)` repeated by every caller, uniqueness checked in Python only, provider errors interpreted in each caller, two definitions of "active". P1, P2, P6, P9, P11, P15.
- **Defaults that turn missing into a value:** `.get(key, 0)`, `.get(key, [])`, `except ...: return []`, `.catch(() => [])`, `x or current_x()`. P4, P7, P11, P18.
- **Absence read as proof:** not returned means deleted, empty list means replace with nothing, not found among active rows means never existed. P3, P4, P6, P7, P11, P15.
- **Distinct states collapsed into one representation:** bare decimal for priced quantities, single entity for a match decision, `list` for complete and partial results, `None` for several meanings, a boolean for a lifecycle. P2, P3, P4, P6, P10, P11, P16.
- **Lifecycle filter used for identity:** `filter(active=True)` in a lookup that decides whether to create. P3, P6.
- **Current or ambient state used to interpret something else:** live price or config for past events, current pack size for old invoices, current office for another office's expense. P2, P5, P18.
- **Check then act with a gap:** existence check then insert, available check then decrement, read then full-record save, queued work using enqueue-time state. P9, P10, P17.
- **Repetition without identity:** retries without an operation ID, payload-based dedupe, automatic conflict retries, retrying non-retryable errors. P8, P11, P17.
- **Guards that hide the failure instead of naming it:** `if x is None: return`, `if not submitted: return`, magic count thresholds, legacy minimum-size checks. P4, P7, P10, P15.
- **Fixes that stop at the code:** writer fixed with no scan for existing bad state, constraint added before production data is understood, incident-level regression tests. P9, P14, P16.
- **Correctness only shown on small or fresh fixtures:** tests that never exceed one page, never grow the row count, or never navigate away and back. P12, P13.
