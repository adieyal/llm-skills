"""Check the public shape and import graph of all capability modules."""

import ast
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
MODULES = SOURCE / "starter_app" / "modules"


def check_root(tree, directory):
    facades = 0
    for node in tree.body:
        if ast.get_docstring(ast.Module(body=[node], type_ignores=[])) is not None:
            continue
        if (
            not isinstance(node, ast.ImportFrom)
            or node.level != 1
            or node.module not in {"facade", "contracts"}
            or any(alias.asname != alias.name or alias.name.startswith("_")
                   for alias in node.names)
        ):
            yield node.lineno, "Use explicit re-exports from .facade or .contracts."
            continue

        origin = directory / f"{node.module}.py"
        classes = set()
        if origin.is_file():
            source = ast.parse(origin.read_text(encoding="utf-8"), filename=str(origin))
            classes = {item.name for item in source.body if isinstance(item, ast.ClassDef)}
        for alias in node.names:
            if alias.name not in classes:
                yield node.lineno, f"Export a class from {origin.name}, not {alias.name}."
        if node.module == "facade":
            facades += len(node.names)
    if facades != 1:
        yield 1, "Export exactly one facade class."


def check_ports(tree):
    for node in tree.body:
        if ast.get_docstring(ast.Module(body=[node], type_ignores=[])) is not None:
            continue
        if isinstance(node, ast.ClassDef):
            continue
        if isinstance(node, ast.ImportFrom) and node.module == "__future__":
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)) and all(
            alias.asname and alias.asname.startswith("_") for alias in node.names
        ):
            continue
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and isinstance(node.annotation, ast.Attribute)
            and node.annotation.attr == "TypeAlias"
        ):
            continue
        yield node.lineno, "Declare port or signature types here and alias imports privately."


def surface_violations(modules):
    if not modules.is_dir():
        yield modules, 1, "Set MODULES to the project's capability directory."
        return
    for directory in sorted(modules.iterdir()):
        if not directory.is_dir() or directory.name.startswith(("_", ".")):
            continue
        for filename in ("__init__.py", "ports.py"):
            path = directory / filename
            if not path.is_file():
                if filename == "__init__.py":
                    yield path, 1, "Add the capability's public package entry point."
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            violations = check_root(tree, directory) if filename == "__init__.py" else check_ports(tree)
            for line, message in violations:
                yield path, line, message


def main():
    violations = list(surface_violations(MODULES))
    for path, line, message in violations:
        print(f"{path.relative_to(ROOT)}:{line}: {message}", file=sys.stderr)
    environment = os.environ.copy()
    environment["PYTHONPATH"] = os.pathsep.join(
        [str(SOURCE)] + ([environment["PYTHONPATH"]] if environment.get("PYTHONPATH") else [])
    )
    result = subprocess.run(
        [sys.executable, "-c",
         "from importlinter.cli import lint_imports_command; lint_imports_command()",
         "--config", ".importlinter", "--no-cache"],
        cwd=ROOT,
        env=environment,
    )
    return result.returncode or int(bool(violations))


if __name__ == "__main__":
    sys.exit(main())
