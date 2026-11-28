import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ArchitectureTests(unittest.TestCase):
    def check_fixture(self, changes):
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            fixture = Path(directory)
            shutil.copytree(ROOT / "src", fixture / "src", ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "scripts", fixture / "scripts")
            shutil.copyfile(ROOT / ".importlinter", fixture / ".importlinter")
            for relative_path, extra_source in changes.items():
                with (fixture / "src" / "starter_app" / relative_path).open(
                    "a", encoding="utf-8"
                ) as target:
                    target.write(extra_source)
            return subprocess.run(
                [sys.executable, "scripts/check_architecture.py"],
                cwd=fixture,
                capture_output=True,
                text=True,
            )

    def test_accepts_the_starter(self):
        result = self.check_fixture({})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rejects_invalid_surface_declarations(self):
        result = self.check_fixture({
            "modules/reservations/__init__.py": "\ndef helper(): pass\n",
            "modules/reservations/ports.py": "\nstock = object()\n",
        })
        self.assertEqual(result.returncode, 1)
        self.assertIn("Use explicit re-exports", result.stderr)
        self.assertIn("Declare port or signature types", result.stderr)

    def test_rejects_forbidden_imports(self):
        result = self.check_fixture({
            "delivery/cli.py": "\nfrom starter_app.modules.reservations.application import ReserveStock\n"
                               "from starter_app.modules.reservations.ports import Stock\n",
            "modules/reservations/domain.py": "\nfrom starter_app.persistence.stock import InMemoryStock\n"
                                               "from .application import ReserveStock\n",
        })
        self.assertEqual(result.returncode, 1)
        summary = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout)
        for name in (
            "Business dependencies point inward",
            "Business modules are independent of the outer layers",
            "Reservation internals stay within the capability",
            "Only the capability and its adapters import reservation ports",
        ):
            self.assertIn(f"{name} BROKEN", summary)
