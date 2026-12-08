"""Checks that the suite is runnable exactly as the documentation promises.

A test suite has two ways of breaking without a single test failing. It can
stop being collectable: the import path of the package depends on the working
directory, so the suite passes in the repository root and fails everywhere
else. And it can drift away from the count the validation records quote, so
the records describe a suite that no longer exists.

This module covers the first failure. The second is covered by
tools/check_test_count.py, which is not a test module because it must not
change the count it measures.
"""

import ast
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import List, Set

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

#: Name of the environment variable that marks a child process started by
#: this module, so that the child does not start a child of its own.
CHILD_ENVIRONMENT_VARIABLE = "SEA_AD_SNRNA_CHILD"

#: The command the README documents.
DOCUMENTED_COMMAND = (sys.executable, "-m", "pytest", "-q")

#: Packages of this repository, which are not third-party dependencies.
LOCAL_PACKAGES = frozenset({"src"})


def _run(command: object, cwd: Path) -> subprocess.CompletedProcess:
    """Run a command in a child process and return the completed process.

    Args:
        command: The command and its arguments.
        cwd: The working directory of the child process.

    Returns:
        The completed process, with its output captured.
    """
    environment = dict(os.environ)
    environment[CHILD_ENVIRONMENT_VARIABLE] = "1"
    return subprocess.run(list(command), cwd=str(cwd), env=environment,
                          capture_output=True, text=True)


def _python_sources() -> List[Path]:
    """Return every Python source file of the repository."""
    sources = []
    for directory in ("src", "tests", "tools"):
        sources.extend(sorted((REPO_ROOT / directory).glob("*.py")))
    return sources


def _imported_modules() -> Set[str]:
    """Return the top-level modules the repository imports.

    Returns:
        The set of imported top-level module names.
    """
    modules: Set[str] = set()
    for path in _python_sources():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    modules.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                modules.add(node.module.split(".")[0])
    return modules


def _declared_requirements() -> Set[str]:
    """Return the module names the packaging metadata declares.

    Returns:
        The set of declared module names, from the runtime dependencies and
        from the test extra.
    """
    with open(REPO_ROOT / "pyproject.toml", "rb") as handle:
        metadata = tomllib.load(handle)
    requirements = list(metadata["project"]["dependencies"])
    for extra in metadata["project"]["optional-dependencies"].values():
        requirements.extend(extra)
    names = set()
    for requirement in requirements:
        name = requirement.split(">")[0].split("<")[0].split("=")[0].split("[")[0]
        names.add(name.strip())
    return names


def test_documented_command_passes_from_the_repository_root():
    """The command the README documents passes in the repository root."""
    if os.environ.get(CHILD_ENVIRONMENT_VARIABLE):
        pytest.skip("this test starts the documented command; it must not recurse")
    result = _run(DOCUMENTED_COMMAND, REPO_ROOT)
    assert result.returncode == 0, result.stdout + result.stderr


def test_suite_passes_from_a_foreign_working_directory():
    """The suite passes when it is started from outside the repository."""
    if os.environ.get(CHILD_ENVIRONMENT_VARIABLE):
        pytest.skip("this test starts the suite; it must not recurse")
    result = _run(DOCUMENTED_COMMAND + (str(REPO_ROOT / "tests"),), Path.home())
    assert result.returncode == 0, result.stdout + result.stderr


def test_repository_root_is_on_the_import_path():
    """The repository root is importable in a running session."""
    # The paths are compared after resolution, because the repository may sit
    # behind a symbolic link and the two sides would then differ in spelling
    # while naming the same directory.
    paths = {os.path.realpath(entry) for entry in sys.path if entry}
    assert os.path.realpath(str(REPO_ROOT)) in paths


def test_declared_dependencies_match_the_imports():
    """Every dependency is declared, and every declaration is used."""
    declared = _declared_requirements()
    imported = _imported_modules()
    standard = set(sys.stdlib_module_names) | {"__future__"}
    third_party = imported - standard - LOCAL_PACKAGES
    assert third_party <= declared, (
        "imported but not declared: {}".format(sorted(third_party - declared))
    )
    unused = {name for name in declared if name not in imported}
    assert not unused, "declared but never imported: {}".format(sorted(unused))
