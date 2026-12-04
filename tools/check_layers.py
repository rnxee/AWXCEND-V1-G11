"""Check that the client code keeps to its MVVM layers.

Allowed imports between AWXCEND's own packages (anything else is a violation):
    views       -> viewmodels, ui, app_info, and the legacy modules listed in LEGACY below
    viewmodels  -> data, services
    data        -> api (the backend client), data
    services    -> (nothing of ours)

Run from the project root:  py tools/check_layers.py
Exit code 0 when there are no violations, 1 otherwise. Legacy imports are reported separately as
technical debt and do not fail the check until those screens are moved to MVVM.
"""
import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
LAYERS = ("views", "viewmodels", "data", "services")
SHARED = {"ui", "app_info", "config", "app_logging"}
ALLOWED = {
    "views": {"viewmodels", "ui", "app_info", "views"},
    "viewmodels": {"data", "services", "viewmodels"},
    "data": {"api", "data"},
    "services": {"services"},
}
# Screens written before the MVVM refactor still reach these directly. Listed so the debt is visible.
LEGACY = {"api", "offline_store", "gps", "pose", "config"}


def layer_of(path: Path) -> str | None:
    rel = path.relative_to(SRC).parts
    return rel[0] if rel and rel[0] in LAYERS else None


def imported_tops(tree: ast.AST) -> set[str]:
    tops = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            tops.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            tops.add(node.module.split(".")[0])
    return tops


def main() -> int:
    ours = {p.stem for p in SRC.glob("*.py")} | {p.name for p in SRC.iterdir() if p.is_dir()}
    violations, debt = [], []
    for path in sorted(SRC.rglob("*.py")):
        layer = layer_of(path)
        if layer is None:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for top in sorted(imported_tops(tree) & ours):
            if top in ALLOWED[layer] or (layer == "views" and top in SHARED):
                continue
            rel = path.relative_to(SRC.parent).as_posix()
            if layer == "views" and top in LEGACY:
                debt.append(f"{rel}: imports {top} (legacy screen, not yet MVVM)")
            else:
                violations.append(f"{rel}: {layer} may not import {top}")
    print("Layer check: views -> viewmodels -> data/services")
    for line in violations:
        print("  VIOLATION", line)
    for line in debt:
        print("  DEBT     ", line)
    print(f"{len(violations)} violation(s), {len(debt)} legacy import(s) recorded as technical debt")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
