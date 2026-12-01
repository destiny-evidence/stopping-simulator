# stopping-sim

## Getting started

Install dependencies and set up the development environment

```
uv sync
uv add -e .
```

## Development

Run code quality checks before committing:

```
uv run prek run --all-files
```

The hooks check Python with ruff and ty,
and JavaScript and JSON with Biome, configured in `biome.json`.
tsc checks the JSDoc types of the buscar package against `js/buscar/tsconfig.json`.
prek, ruff and ty are dev dependencies locked in `uv.lock`,
and Biome and TypeScript are pinned in `mise.toml`, with checksums in `mise.lock`.
CI runs the same hooks, and installs its tools only from `mise.lock`.

## Calculator

`web/index.html` is a static calculator with no build step.
It estimates how many records a review screens before the buscar stopping criterion fires,
given the number of records, prevalence, ranking quality, target recall and confidence level.
It shows an estimate from the expected recall curve as soon as an input changes,
and replaces it with the median and a range of 200 simulated reviews,
between the percentiles set by the confidence level (5th–95th at 95%),
run in a Web Worker and updated as they complete.
The inputs are stored in the URL hash, so a scenario can be shared as a link.
The formulas are in `web/calc.mjs` and the simulation in `web/sim.mjs`,
which mirror `src/stopping_sim/theory.py` and `src/stopping_sim/sim.py`.

The workflow in `.github/workflows/pages.yml` runs the tests on every push and pull request,
and publishes `web/` to GitHub Pages from `main` when they pass.

## buscar package

`js/buscar` holds the buscar stopping criterion as a JavaScript package with no dependencies.
Its functions `calculateH0`, `recallFrontier` and `retrospectiveH0` follow buscarpy for bias 1,
and `irrelevantRunH0` computes the test of the buscar web calculator
from the counts of records screened, relevant records found
and irrelevant records since the last relevant one.
The calculator pages import the package through `web/buscar`, a link to `js/buscar/src`,
and the Pages workflow publishes the linked files.
The package is marked private, so npm refuses to publish it.
Its README describes the functions.

## Tasks

Node and uv versions are pinned in `mise.toml`, which also defines the project tasks:

```
mise run test         # Python and JS tests
mise run fixtures     # regenerate tests/fixtures/theory.json after changing theory.py or sim.py
mise run conformance  # regenerate js/buscar/test/conformance.json from buscarpy
mise run serve        # serve the calculator at http://localhost:8000
mise run lint         # pre-commit hooks on all files
```

The JS tests compare `web/calc.mjs` and `web/sim.mjs` with reference values
in `tests/fixtures/theory.json`, written by the Python implementation.
The package tests compare `js/buscar` with values from buscarpy 0.0.2
in `js/buscar/test/conformance.json`, written by `stopping_sim.conformance`.
