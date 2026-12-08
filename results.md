# Results

Software verification records for this repository. Every record below is an
executed run of the committed code; none of them is a scientific result.

## Verification run — 2026-11-02

**Generated 2026-11-02 by executing this repository's own test suite against the
current `main`.**

| Metric | Value |
|---|---|
| Tests passed | **20** |
| Tests failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Wall clock | 1.1 s |
| Environment | Python 3.11, CPU-only, no GPU |

Reproduce with:

```bash
PYTHONPATH=$PWD:$PWD/src pytest -q
```

### What this establishes

- The code imports cleanly and **20 tests pass with 0 failures**.
- That is real evidence, and it is the kind of evidence this project previously
  lacked.

### What this does NOT establish

- **No scientific claim is verified by a passing unit test.** These tests check
  that functions behave as specified -- not that a biological or computational
  hypothesis holds.
- **No benchmark, metric, or comparative result was reproduced.** The unit tests
  are not experiments.
- **Coverage was not measured.** A passing suite can still leave large areas
  untested.
- **Statistical significance was not assessed.** No experiment was run, so there
  is nothing to test.

### Negative and unverified results

Recorded explicitly, so they are not mistaken for successes:

- **No empirical result was reproduced for this repository.** Any finding
  described in the README or `docs/` was not re-derived here.
- **The test suite passing is not evidence the research is correct.** It is
  evidence the code is internally consistent.

### Reproducing

```bash
PYTHONPATH=$PWD:$PWD/src pytest -q
```

## Verification run — 2026-12-08

**Generated 2026-12-08 by executing this repository's own test suite against the
committed tree of this sweep.**

| Metric | Value |
|---|---|
| Tests passed | **24** |
| Tests failed | 0 |
| Errors | 0 |
| Skipped | 0 |
| Wall clock | 2.41 s |
| Environment | Python 3.11.2, CPU-only, numpy 2.4.6, pytest 9.2.0 |

Reproduce with:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

### What this establishes

- The code imports cleanly and **24 tests pass with 0 failures**: the 20
  contract tests of the 2026-11-02 run, whose estimator code is unchanged, plus
  four suite-integrity checks added on 2026-12-08.
- The suite collects and passes when it is started from a working directory
  outside the repository. The 2026-11-02 run could not do that: the import
  path then depended on the working directory and on an empty `conftest.py`
  whose purpose was undocumented.
- The three backends still recover 100% of the planted state labels on the
  simulated spatial data (accuracy 1.000 for each), and the tangram median
  uncertainty is still 0.242.

### What this does NOT establish

- **No scientific claim is verified by a passing unit test.** These tests check
  that functions behave as specified -- not that a biological or computational
  hypothesis holds.
- **No benchmark, metric, or comparative result was reproduced.** The unit tests
  are not experiments.
- **Coverage was not measured.** A passing suite can still leave large areas
  untested.
- **Statistical significance was not assessed.** No experiment was run, so there
  is nothing to test.
- **No pre-registered cell was filled.** The tables of `docs/RESULTS.md` that
  await real data are unchanged, and the analysis plan was not amended.

### Negative and unverified results

Recorded explicitly, so they are not mistaken for successes:

- **No empirical result was reproduced for this repository.** Any finding
  described in the README or `docs/` was not re-derived here.
- **The test suite passing is not evidence the research is correct.** It is
  evidence the code is internally consistent.
- **The continuous-integration run of this sweep is not cited yet.** It is added
  to this record once the branch has been merged and the run has finished.

### Reproducing

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```
