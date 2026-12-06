# LLM Skills

A version-controlled library of portable [Agent Skills](https://agentskills.io/).
Each directory under `skills/` is an independently installable skill package.

## Install

Install all or selected skills with the [Skills CLI](https://www.skills.sh/docs/cli):

```sh
# Install globally for Codex
npx skills add adieyal/llm-skills --agent codex --global --yes

# Install globally for Claude Code
npx skills add adieyal/llm-skills --agent claude-code --global --yes
```

Omit `--global` to install into the current project instead.

## Included skills

- `packets` — produces approved, independently verifiable work-packet manifests.
- `packet-runner` — executes approved work-packet manifests.
- `business-module` — designs and audits Clean Architecture business modules. Superseded by `python-clean-architecture`.
- `python-quality` — audits Python contracts, typing, exceptions, architecture, and tests.
- `python-clean-architecture` — designs, builds and audits Python backends to the [cleancut](https://github.com/adieyal/cleancut) clean-architecture standard.
- `assumption-audit` — finds code that relies on unstated business assumptions and reports only failures it can prove.
- `samwise-gardening`, `samwise-offer`, `samwise-setup` — Samwise, a codebase gardener: a weekly read-only offer, and on a yes a pass that turns each repeated mistake into a rule (a [cleancut](https://github.com/adieyal/cleancut) rule where it applies to any Python service). Settings live in `~/.config/samwise/config.toml`.

## Workflow gallery

### Packets

![Packets workflow](assets/images/packets.png)

**Overview:** Turns an authorized objective into a small, machine-readable plan
that other agents can execute without rediscovering the intent.

**What it does:** Defines acceptance criteria, non-goals, packet boundaries,
dependencies, path authority, stop conditions, and behavior-based proof in a
validated `.agent-packets/<plan-id>.yaml` manifest. It plans; it does not
implement work or create goals.

**When to use it:** Before a bounded change that needs parallel work,
accountable ownership, or a clear execution handoff. Use it for planning and
drift review, not for a simple one-file edit.

**Copy-paste prompt:**

```text
Create a packet plan for this objective: <objective>.
```

### Packet runner

![Packet runner workflow](assets/images/packet-runner.png)

**Overview:** Runs an explicitly authorized objective from packet design through
parallel implementation, audit, repair, and integrated proof.

**What it does:** Plans the work with `packets`, delegates only independent
packets, keeps each agent inside its declared authority, audits the integrated
result, and limits repair iterations. It preserves the repository’s rules for
commits and production actions.

**When to use it:** When you want to start a concrete, parallelizable
implementation goal — not when you only want a plan, a read-only review, or an
unbounded exploratory task.

**Copy-paste prompt:**

```text
Use the packet runner to implement this objective: <objective>.
```

### Business module

![Business module workflow](assets/images/business-module.png)

**Overview:** Keeps backend capabilities shaped as coherent business modules
rather than framework-shaped collections of services and models.

**What it does:** Designs, builds, refactors, or audits bounded-context modules
with a pure domain layer, application workflows, explicit ports, thin facades,
and infrastructure adapters kept outside the module boundary.

**When to use it:** When adding a backend capability, extracting one from a
mixed codebase, or reviewing a module for dependency-direction, public-contract,
or ownership drift.

**Copy-paste prompt:**

```text
Use the business-module skill to design <capability-name>.
```

### Python quality

![Python quality workflow](assets/images/python-quality.png)

**Overview:** Performs a strict code-quality review that focuses on correctness
at boundaries, not merely formatting and lint output.

**What it does:** Audits imports, type contracts, input coercion, mutability,
exceptions, ordering, architecture, and test quality. It returns
severity-ranked, file-and-line findings with concrete fixes and verification
gaps; when asked to fix, it makes minimal in-scope repairs and reruns checks.

**When to use it:** Before merging Python changes, when reviewing a risky
boundary or refactor, or when linting passes but you want a deeper assessment of
runtime and maintenance risk.

**Copy-paste prompt:**

```text
Audit these changes using the python-quality skill.
```

## Conventions

Skills follow the open Agent Skills standard: a folder named after the skill
with a `SKILL.md` file containing YAML frontmatter. Keep detailed material in
`references/`, executable helpers in `scripts/`, and templates or static files
in `assets/`.

Validate an individual package before publishing:

```sh
skills-ref validate skills/<skill-name>
```

Review all instructions and bundled scripts before installation; skills are
part of the agent supply chain.
