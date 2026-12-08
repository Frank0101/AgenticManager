"""Checks that every name a skill's shared module, scripts/common.py, imports
is used: by the module itself, or by another of the skill's scripts or tests,
which import the library's names from it. Pyright reports unused imports,
but each skill's common.py turns that off, since it takes the names other
scripts import from there for unused: this check catches what a change
leaves behind there instead.
Run with: python3 tests/run.py repo
"""

import ast
import glob
import os
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))


def imported(tree):
    """The names a module's top-level imports bind."""
    return {(alias.asname or alias.name).split(".")[0] for node in tree.body
            if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}


def used(tree):
    """The names a module reads."""
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}


def taken_from_common(tree):
    """The names a module takes from common: those it imports from it, and
    those it reads as common.<name>."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "common":
            names |= {alias.name for alias in node.names}
        elif (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
              and node.value.id == "common"):
            names.add(node.attr)
    return names


def parse(path):
    """The module at `path`, parsed."""
    with open(path, encoding="utf-8") as f:
        return ast.parse(f.read())


class ReexportsTest(unittest.TestCase):
    def test_every_name_common_imports_is_used(self):
        for common in sorted(glob.glob(os.path.join(REPO_ROOT, "skills", "*", "scripts", "common.py"))):
            skill = common.split(os.sep)[-3]
            with self.subTest(skill):
                tree = parse(common)
                others = [path for path in glob.glob(os.path.join(os.path.dirname(common), "*.py"))
                          + glob.glob(os.path.join(REPO_ROOT, "tests", skill, "*.py")) if path != common]
                taken = set().union(*(taken_from_common(parse(path))
                                      for path in others))
                self.assertEqual(sorted(imported(tree) - used(tree) - taken), [],
                                 f"{skill}/scripts/common.py: drop each from its imports, as nothing uses it")


if __name__ == "__main__":
    unittest.main()
