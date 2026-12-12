"""The hexagonal rule, checked: domain and application never import frameworks or SDKs."""

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[2] / "src" / "portfolio"
INNER_LAYERS = ("domain", "application")
ALLOWED_PREFIXES = ("portfolio.domain", "portfolio.application")


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def _is_stdlib(name: str) -> bool:
    import sys

    return name.split(".")[0] in sys.stdlib_module_names


@pytest.mark.parametrize("layer", INNER_LAYERS)
def test_inner_layers_import_only_stdlib_and_inner_layers(layer: str) -> None:
    offenders = {
        f"{path.relative_to(PACKAGE)}: {name}"
        for path in (PACKAGE / layer).rglob("*.py")
        for name in _imports(path)
        if not (_is_stdlib(name) or name.startswith(ALLOWED_PREFIXES))
    }
    assert not offenders, f"Inner layers must not import outer code: {sorted(offenders)}"
