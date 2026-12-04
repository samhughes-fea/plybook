"""plybook's boundaries with the packages around it.

    implicit_geometry_kernel, laminate_constitutive_model  <-  plybook  <-  tidalshell

plybook may import NumPy, the standard library, laminate-constitutive-model and the
geometry kernel. shell-fem, anisotropic-section-model and 1d-fem take its laminates
through the maps and callbacks they already accept, so plybook never imports them
and they never import plybook. Every import is checked, including ones inside
functions.
"""

import ast
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
ROOT = SRC / "plybook"
ALLOWED_SUITE = {"laminate_constitutive_model", "implicit_geometry_kernel"}
FORBIDDEN_SUITE = {"shell_fem", "anisotropic_section_model", "onedfem", "bem", "rotor_dynamics", "tidalshell"}
THIRD_PARTY = {"numpy"}


def _imports(path):
    for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, node.lineno
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            yield node.module, node.lineno


def _found(predicate):
    return [f"{p.relative_to(SRC)}:{line} imports {target}"
            for p in sorted(ROOT.rglob("*.py")) for target, line in _imports(p)
            if predicate(target.split(".")[0])]


def test_imports_no_tool_above_it():
    assert _found(lambda top: top in FORBIDDEN_SUITE) == []


def test_imports_only_its_declared_dependencies():
    allowed = ALLOWED_SUITE | THIRD_PARTY | set(sys.stdlib_module_names) | {"plybook"}
    assert _found(lambda top: top not in allowed) == []
