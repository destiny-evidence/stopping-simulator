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

`docs/index.html` is a static calculator for GitHub Pages, served from `/docs` on `main`.
It estimates how many records a review screens before the buscar stopping criterion fires,
given the number of records, prevalence, ranking quality, target recall and confidence level.
It shows an estimate from the expected recall curve as soon as an input changes,
and replaces it with the median and a range of 200 simulated reviews,
between the percentiles set by the confidence level (5th–95th at 95%),
run in a Web Worker and updated as they complete.
The formulas are in `docs/calc.mjs` and the simulation in `docs/sim.mjs`,
which mirror `src/stopping_sim/theory.py` and `src/stopping_sim/sim.py`.

Preview it locally with

```
python -m http.server -d docs
```

## Tests

```
uv run pytest
node --test tests/js/calc.test.mjs
```

The JS tests compare `docs/calc.mjs` with reference values in `tests/fixtures/theory.json`.
After changing `theory.py`, regenerate them with

```
uv run python -m stopping_sim.fixtures tests/fixtures/theory.json
```
