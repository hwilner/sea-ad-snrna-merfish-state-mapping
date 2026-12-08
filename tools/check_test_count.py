#!/usr/bin/env python3
"""Check that the validation records state the test count the suite collects.

A validation record that quotes a test count makes a claim about the suite:
it says the suite has that many tests. Nothing checked that claim, so a
document could keep describing a suite that no longer exists, and the
number in the record would be the only evidence a reader had.

This check collects the suite and compares the collected count with the
count quoted in every document that states one. The rules for finding the
live count are deliberately narrow, so that a dated historical row is not
mistaken for the current claim:

- README.md: the row of the validation table that starts with
  "| Synthetic test suite".
- docs/RESULTS.md: the last row of the Table 8 validation record.
- results.md: the last "Tests passed" row of a verification record.

Usage:
    python tools/check_test_count.py
"""

import os
import re
import subprocess
import sys
import tempfile
from typing import Dict, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

README_PATH = os.path.join(REPO_ROOT, "README.md")
RESULTS_TABLE_PATH = os.path.join(REPO_ROOT, "docs", "RESULTS.md")
RESULTS_RECORD_PATH = os.path.join(REPO_ROOT, "results.md")

#: Matches a stated test count, for example "24 passed / 0 failed".
COUNT_PATTERN = re.compile(r"(\d+)\s+passed\s*/\s*0\s+failed")

#: Matches the test count of a verification record in results.md.
RECORD_PATTERN = re.compile(r"\|\s*Tests passed\s*\|\s*\*\*(\d+)\*\*\s*\|")


def _read(path: str) -> str:
    """Return the contents of a file."""
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _collect() -> int:
    """Return the number of tests the suite collects.

    Returns:
        The collected test count.

    Raises:
        RuntimeError: If the suite cannot be collected at all.
    """
    # The suite is collected from a directory outside the repository, so
    # that this check also fails when the import contract of the suite is
    # broken and the tests can only be collected from the repository root.
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q",
         os.path.join(REPO_ROOT, "tests")],
        cwd=tempfile.gettempdir(), capture_output=True, text=True)
    match = re.search(r"(\d+) tests? collected", result.stdout)
    if match is None:
        raise RuntimeError("the suite did not report a collected test count:" + chr(10)
                           + result.stdout + result.stderr)
    return int(match.group(1))


def _count_in_readme(text: str) -> Optional[int]:
    """Return the test count quoted in the README validation table.

    Args:
        text: Contents of the README.

    Returns:
        The quoted count, or None when the README states none.
    """
    for line in text.splitlines():
        if line.startswith("| Synthetic test suite"):
            match = COUNT_PATTERN.search(line)
            if match is not None:
                return int(match.group(1))
    return None


def _count_in_results_table(text: str) -> Optional[int]:
    """Return the test count quoted in the last row of the validation table.

    Args:
        text: Contents of the results table.

    Returns:
        The quoted count, or None when the table states none.
    """
    lines = text.splitlines()
    header = None
    for number, line in enumerate(lines):
        if line.startswith("| Branch | Tests | Result |"):
            header = number
            break
    if header is None:
        return None
    count = None
    for line in lines[header + 1:]:
        if not line.startswith("|"):
            break
        match = COUNT_PATTERN.search(line)
        if match is not None:
            count = int(match.group(1))
    return count


def _count_in_results_record(text: str) -> Optional[int]:
    """Return the test count quoted in the newest verification record.

    Args:
        text: Contents of the verification record.

    Returns:
        The quoted count, or None when the record states none.
    """
    counts = RECORD_PATTERN.findall(text)
    if not counts:
        return None
    return int(counts[-1])


def main() -> int:
    """Compare the quoted test counts with the collected test count.

    Returns:
        The process exit code, zero when every document agrees.
    """
    try:
        collected = _collect()
    except RuntimeError as exc:
        print("FAIL: {}".format(exc))
        return 1

    claims: Dict[str, Optional[int]] = {
        "README.md": _count_in_readme(_read(README_PATH)),
        "docs/RESULTS.md": _count_in_results_table(_read(RESULTS_TABLE_PATH)),
        "results.md": _count_in_results_record(_read(RESULTS_RECORD_PATH)),
    }
    failures = []
    for name, count in claims.items():
        if count is None:
            failures.append("{} states no test count".format(name))
        elif count != collected:
            failures.append("{} states {} tests but the suite collects {}".format(
                name, count, collected))
    for failure in failures:
        print("FAIL: {}".format(failure))
    if failures:
        return 1
    print("PASS: the validation records state the {} tests the suite collects".format(
        collected))
    return 0


if __name__ == "__main__":
    sys.exit(main())
