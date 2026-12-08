#!/usr/bin/env python3
"""Prove that the repository's own checks can fail.

A check that cannot fail is worse than no check, because it looks like
coverage. This harness copies the repository into a temporary directory,
applies one change at a time, runs the check that has to notice it, and
reports the outcome.

A change that applies nothing is a failure of the harness, not a pass: an
unreached mutation would leave a blind spot that is believed to be covered.

Usage:
    python tools/check_guards.py
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Callable, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: One change to apply to the copy of the repository: the path of the file,
#: the text to replace and the text to put in its place. A replacement of
#: None deletes the file.
Edit = Tuple[str, str, Optional[str]]

#: A change, the command that has to notice it, and the edits that make
#: the change.
Mutation = Tuple[str, Tuple[str, ...], Callable[[str], List[Edit]]]


def _read(path: str) -> str:
    """Return the contents of a file."""
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _write(path: str, text: str) -> None:
    """Write text to a file."""
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _copy_tree(root: str, destination: str) -> None:
    """Copy the repository into a temporary directory.

    Args:
        root: The repository to copy.
        destination: The directory to copy it into.
    """
    shutil.copytree(root, destination,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache",
                                                  "*.egg-info", "*.pyc"))


def _edit_readme_count(root: str) -> List[Edit]:
    """Return the edit that raises the count quoted in the README.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.

    Raises:
        ValueError: If the README states no count to change.
    """
    text = _read(os.path.join(root, "README.md"))
    for line in text.splitlines():
        if line.startswith("| Synthetic test suite"):
            match = re.search(r"\d+ passed / 0 failed", line)
            if match is None:
                raise ValueError("the README validation row states no count")
            count = int(match.group(0).split()[0])
            return [("README.md", match.group(0),
                     "{} passed / 0 failed".format(count + 1))]
    raise ValueError("the README states no validation row")


def _edit_results_table_count(root: str) -> List[Edit]:
    """Return the edit that raises the count quoted in the validation table.

    The last row of the table is the live claim, so that is the row that is
    changed; the older rows are history and are left alone.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.

    Raises:
        ValueError: If the validation table states no count to change.
    """
    path = os.path.join(root, "docs", "RESULTS.md")
    lines = _read(path).splitlines()
    header = None
    for number, line in enumerate(lines):
        if line.startswith("| Branch | Tests | Result |"):
            header = number
            break
    if header is None:
        raise ValueError("the validation table is missing")
    found = None
    for line in lines[header + 1:]:
        if not line.startswith("|"):
            break
        match = re.search(r"\d+ passed / 0 failed", line)
        if match is not None:
            found = match
    if found is None:
        raise ValueError("the validation table states no count")
    count = int(found.group(0).split()[0])
    return [("docs/RESULTS.md", found.group(0),
             "{} passed / 0 failed".format(count + 1))]


def _edit_results_record_count(root: str) -> List[Edit]:
    """Return the edit that raises the count quoted in the verification record.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.

    Raises:
        ValueError: If the verification record states no count to change.
    """
    text = _read(os.path.join(root, "results.md"))
    matches = list(re.finditer(r"\|\s*Tests passed\s*\|\s*\*\*\d+\*\*\s*\|", text))
    if not matches:
        raise ValueError("the verification record states no count")
    match = matches[-1]
    count = int(re.search(r"\d+", match.group(0)).group(0))
    return [("results.md", match.group(0),
             "| Tests passed | **{}** |".format(count + 1))]


def _edit_figure(root: str) -> List[Edit]:
    """Return the edit that changes the committed figure.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.
    """
    return [("docs/figures/01-concept-schematic.svg", "</svg>", "</svg><!-- mutation -->")]


def _edit_caption(root: str) -> List[Edit]:
    """Return the edit that drops a stage from the caption.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.
    """
    return [("docs/figures/concept_figure.md",
             " (DAM microglia, DAA astrocytes, vulnerable neurons)", "")]


def _edit_alt_text(root: str) -> List[Edit]:
    """Return the edit that weakens the alternative text of the figure.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.
    """
    return [("docs/INTRODUCTION.md",
             "![Concept figure: deep but location-blind snRNA-seq",
             "![Concept figure: a generic illustration of the data")]


def _edit_uncollectable_suite(root: str) -> List[Edit]:
    """Return the edit that leaves the suite impossible to collect.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.
    """
    return [("tests/test_state_mapping.py",
             "    BaseMapper,\n",
             "    BaseMapper,\n    NoSuchName,\n")]


def _edit_dependency_declaration(root: str) -> List[Edit]:
    """Return the edit that drops the NumPy dependency from the metadata.

    Args:
        root: The copy of the repository.

    Returns:
        The edits that make the change.
    """
    return [("pyproject.toml", "dependencies = [\"numpy>=1.23\"]", "dependencies = []")]


#: Every mutation the harness applies, with the check that has to catch it.
MUTATIONS: Tuple[Mutation, ...] = (
    ("the README quotes one test too many", ("tools/check_test_count.py",),
     _edit_readme_count),
    ("the validation table quotes one test too many", ("tools/check_test_count.py",),
     _edit_results_table_count),
    ("the verification record quotes one test too many", ("tools/check_test_count.py",),
     _edit_results_record_count),
    ("the committed figure drifts from its rendering",
     ("tools/render_concept_figure.py", "--check"), _edit_figure),
    ("the caption stops naming a stage",
     ("tools/render_concept_figure.py", "--check"), _edit_caption),
    ("the alternative text stops naming a stage",
     ("tools/render_concept_figure.py", "--check"), _edit_alt_text),
    ("the suite cannot be collected", ("tools/check_test_count.py",),
     _edit_uncollectable_suite),
    ("the packaging metadata drops the NumPy dependency",
     ("-m", "pytest", "-q", "tests/test_suite_integrity.py"),
     _edit_dependency_declaration),
)


def _run_command(command: Tuple[str, ...], root: str) -> subprocess.CompletedProcess:
    """Run one of the repository checks inside the copy.

    Args:
        command: The check, as a path relative to the repository root, or as
            arguments for the interpreter.
        root: The copy of the repository.

    Returns:
        The completed process, with its output captured.
    """
    if command[0] == "-m":
        argv = [sys.executable] + list(command)
    else:
        argv = [sys.executable] + [os.path.join(root, part) for part in command]
    return subprocess.run(argv, cwd=root, capture_output=True, text=True)


def main() -> int:
    """Apply every mutation and report whether a check noticed it.

    Returns:
        The process exit code, zero when every mutation was caught.
    """
    failures: List[str] = []
    for name, command, edit in MUTATIONS:
        with tempfile.TemporaryDirectory() as directory:
            root = os.path.join(directory, "repo")
            _copy_tree(REPO_ROOT, root)
            try:
                edits = edit(root)
            except (OSError, ValueError) as exc:
                failures.append("{}: the mutation could not be prepared: {}".format(
                    name, exc))
                continue
            applied = 0
            try:
                for relative, old, new in edits:
                    target = os.path.join(root, relative)
                    if not os.path.exists(target):
                        raise ValueError("{} does not exist".format(relative))
                    text = _read(target)
                    if old not in text:
                        raise ValueError("{} does not contain the text to change".format(
                            relative))
                    if new is None:
                        os.remove(target)
                    else:
                        _write(target, text.replace(old, new, 1))
                    applied += 1
            except (OSError, ValueError) as exc:
                failures.append("{}: the mutation applied nothing: {}".format(name, exc))
                continue
            result = _run_command(command, root)
            if result.returncode == 0:
                failures.append("{}: {} still passed".format(name, " ".join(command)))
            else:
                print("PASS: {} is caught by {}".format(name, " ".join(command)))
    for failure in failures:
        print("FAIL: {}".format(failure))
    if failures:
        return 1
    print("PASS: every mutation of the repository checks is caught")
    return 0


if __name__ == "__main__":
    sys.exit(main())
