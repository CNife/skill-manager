"""Mechanical guard for the component boundaries declared in ``.ael/system.k``."""

from __future__ import annotations

import ast
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SYSTEM_K = REPO_ROOT / ".ael" / "system.k"
SRC_DIR = REPO_ROOT / "src" / "skill_manager"

COMPONENT_RE = re.compile(
    r'^[a-z_]+ = ael\.Component\("([^"]+)"\) \{\n(.*?)^\}', re.MULTILINE | re.DOTALL
)
BIND_RE = re.compile(
    r'^bind_[a-z_]+ = impl\.Bind\(ref\.component\("([^"]+)"\)\) \{\n(.*?)^\}',
    re.MULTILINE | re.DOTALL,
)
FORBID_RE = re.compile(r'ael\.Forbid\(ref\.component\("([^"]+)"\)\)')
GLOB_RE = re.compile(r'impl\.glob\("([^"]+)"\)')


def _load_architecture() -> tuple[dict[str, set[str]], dict[str, str]]:
    spec = SYSTEM_K.read_text(encoding="utf-8")
    forbids: dict[str, set[str]] = {}
    for name, body in COMPONENT_RE.findall(spec):
        forbids[name] = set(FORBID_RE.findall(body))
    module_to_component: dict[str, str] = {}
    for component, body in BIND_RE.findall(spec):
        for pattern in GLOB_RE.findall(body):
            path = REPO_ROOT / pattern
            module_to_component[path.stem] = component
    return forbids, module_to_component


def _imported_components(source_file: Path) -> set[str]:
    tree = ast.parse(source_file.read_text(encoding="utf-8"), filename=str(source_file))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            if node.module == "skill_manager":
                modules.update(alias.name for alias in node.names)
    components: set[str] = set()
    for module in modules:
        parts = module.split(".")
        if parts[0] == "skill_manager":
            if len(parts) > 1:
                components.add(parts[1])
            for part in parts[1:]:
                components.add(part)
    return components


def forbidden_dependency_errors(
    source_file: Path,
    component: str,
    forbids: dict[str, set[str]],
    module_to_component: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    for imported in sorted(_imported_components(source_file)):
        target = module_to_component.get(imported)
        if target is not None and target in forbids.get(component, set()):
            errors.append(f"{source_file.name} ({component}) imports forbidden {target}")
    return errors


def test_source_modules_respect_ael_component_forbids() -> None:
    forbids, module_to_component = _load_architecture()
    assert "cli" in forbids and forbids["board"] >= {"cli", "picker", "render", "sources", "links"}

    files = sorted(
        path
        for path in SRC_DIR.glob("*.py")
        if path.name not in {"__init__.py", "__main__.py"} and not path.name.startswith("_")
    )
    assert files
    errors: list[str] = []
    for path in files:
        component = module_to_component[path.stem]
        errors.extend(forbidden_dependency_errors(path, component, forbids, module_to_component))
    assert errors == []


def test_every_source_module_has_an_owner_binding() -> None:
    _forbids, module_to_component = _load_architecture()
    files = [path for path in SRC_DIR.glob("*.py") if not path.name.startswith("_")]
    unowned = [path.name for path in files if path.stem not in module_to_component]
    assert unowned == []
    assert {"cli", "__init__", "__main__"} <= set(module_to_component)


def test_forbidden_dependency_check_catches_synthetic_violation(tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text("from skill_manager.board import Board\n", encoding="utf-8")
    forbids = {"sample": {"board"}}
    module_to_component = {"sample": "sample", "board": "board"}
    assert forbidden_dependency_errors(source, "sample", forbids, module_to_component) == [
        "sample.py (sample) imports forbidden board"
    ]
