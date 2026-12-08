"""Make the repository root importable for the test suite.

The interface lives in the src package and the tests import it by its
repository path (from src.state_mapping import ...), so the repository root
has to be on the import path. The pytest configuration in pyproject.toml
does this for pytest 7 and newer; this file keeps the import working for a
bare pytest run, for an older pytest, and for any working directory.

The file used to be empty, so its role was invisible and the suite failed
with a bare ModuleNotFoundError as soon as it was removed.
"""

import os
import sys

_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))

if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

