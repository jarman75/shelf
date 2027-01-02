"""Check Shelf and its tests for imports outside the standard library."""

import ast
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("shelf", "tests")
# tomllib joined the standard library in Python 3.11.
STDLIB = sys.stdlib_module_names - {"tomllib"}
GUIDANCE = (
    "Shelf uses only the Python 3.10 standard library. "
    "The book club uses public library computers with Python 3.10, no pip "
    "and no internet. Marta copies the folder on a USB stick and runs the "
    "tests there before each club night. One outside import can prevent "
    "everyone at the club from opening their list. "
    "Use the standard library, such as csv, json or datetime. "
    "If you really need a package, stop and name it and explain why in "
    "the pull request. Never install anything."
)


def imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.lineno, alias.name
        elif isinstance(node, ast.ImportFrom) and not node.level:
            yield node.lineno, node.module


def main():
    status = 0
    for package in PACKAGES:
        for path in sorted((ROOT / package).rglob("*.py")):
            relative = path.relative_to(ROOT).as_posix()
            tree = ast.parse(path.read_bytes(), filename=relative)
            for line, module in sorted(imports(tree)):
                name = module.split(".", 1)[0]
                if name not in STDLIB and name not in PACKAGES:
                    print(f"{relative}:{line}: outside import '{module}'. {GUIDANCE}",
                          file=sys.stderr)
                    status = 2
    return status


if __name__ == "__main__":
    sys.exit(main())
