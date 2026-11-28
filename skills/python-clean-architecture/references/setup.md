# Set up the starter or adopt its checks

## New project

From the skill directory, generate a project at a path that does not yet exist:

```sh
python3 scripts/bootstrap.py ./inventory-project --package inventory_app
cd inventory-project
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
git init
pre-commit install
python -m inventory_app.delivery.cli 5 2
python -m unittest discover -s tests -v
pre-commit run architecture --all-files
```

The CLI should print `Remaining units: 3`. Try `5 6` to see the typed
rejection mapped to exit status 1. The starter uses Python 3.9
syntax. Adjust `requires-python` and the development dependencies to match the
project's supported interpreter. Keep the project's formatter and general
Python linter when it already has them.

CI can run `python scripts/check_architecture.py` and the test command from the
project root after installing the same development dependencies. The local hook
uses the active environment's `python`. It runs even on deletion-only changes
or changes to the architecture configuration.

## Existing project

1. Locate the import root, capability namespace, composition, delivery,
   persistence, and integration packages. Run existing architecture checks
   before changing configuration and record the baseline revision.
2. Adapt the starter's `.importlinter` and `scripts/check_architecture.py`
   to those paths. Reuse the repo's architecture checks where equivalent.
   Keep layer contracts across adopted capabilities. For every adopted
   capability, protect its internals and its ports with separate contracts.
   Protect adapter contracts with a capability-specific list of permitted
   importers. As the application acquires outer packages or framework
   dependencies, add their actual import paths to the forbidden contracts.
3. Map the AST checker to the project's export convention. The starter expects
   explicit self-aliased re-exports from `facade.py` and `contracts.py`.
   `ports.py` allows classes, annotated type aliases, and private import aliases.
   The checklist confirms which classes and aliases actually belong there.
4. Add the local hook to the existing pre-commit configuration and invoke the
   same check in CI. Exercise one legal path and one deliberate violation
   before relying on the hook. The starter tests show how to do this in a
   disposable fixture.
5. Roll out by capability if legacy violations are widespread. Make the
   covered scope explicit in both checks. For existing prohibited imports
   within that scope, use exact Import Linter `ignore_imports` edges with
   reasons and remove the entries as the callers migrate.

The starter checks statically visible imports and declaration shapes.
Review dynamic imports, behavior inside classes, writers and transaction
boundaries with the [compliance checklist](compliance-checklist.md).
