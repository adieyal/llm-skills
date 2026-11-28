"""Copy the runnable starter into a new project directory."""

import argparse
import keyword
import re
import shutil
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--package", default="example_app")
    args = parser.parse_args()
    if (
        not re.fullmatch(r"[a-z][a-z0-9_]*", args.package)
        or keyword.iskeyword(args.package)
        or args.package == "__pycache__"
    ):
        parser.error("--package must be a lowercase Python package identifier")

    starter = Path(__file__).resolve().parents[1] / "assets" / "starter"
    args.destination.mkdir()
    try:
        for source in sorted(starter.rglob("*")):
            relative = source.relative_to(starter)
            if "__pycache__" in relative.parts or not source.is_file():
                continue
            target = args.destination / str(relative).replace("starter_app", args.package)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                source.read_text(encoding="utf-8").replace("starter_app", args.package),
                encoding="utf-8",
            )
    except Exception:
        shutil.rmtree(args.destination)
        raise


if __name__ == "__main__":
    main()
