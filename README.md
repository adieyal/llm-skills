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
- `business-module` — designs and audits Clean Architecture business modules.
- `python-quality` — audits Python contracts, typing, exceptions, architecture, and tests.

## Workflow gallery

### Packets

![Packets workflow](assets/images/packets.png)

### Packet runner

![Packet runner workflow](assets/images/packet-runner.png)

### Business module

![Business module workflow](assets/images/business-module.png)

### Python quality

![Python quality workflow](assets/images/python-quality.png)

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
