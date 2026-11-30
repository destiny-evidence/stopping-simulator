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
uvx prek run --all-files
```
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

## Tasks

Node and uv versions are pinned in `mise.toml`, which also defines the project tasks:

```
mise run test       # Python and JS tests
mise run fixtures   # regenerate tests/fixtures/theory.json after changing theory.py or sim.py
mise run serve      # serve the calculator at http://localhost:8000
mise run lint       # pre-commit hooks on all files
```

The JS tests compare `web/calc.mjs` and `web/sim.mjs` with reference values
in `tests/fixtures/theory.json`, written by the Python implementation.
