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
mise run fetch      # download the Zenodo stopping-evaluation results to data/
mise run calibrate  # fit ROC curves to the downloaded rankings, writing calibration/
mise run validate   # compare buscar stops on the rankings with simulations from the fits
mise run serve      # serve the calculator at http://localhost:8000
mise run lint       # pre-commit hooks on all files
```

## Data

`mise run fetch` downloads the stopping-method evaluation results of Repke et al. (2026)
from Zenodo record [18303280](https://doi.org/10.5281/zenodo.18303280) (CC-BY-4.0)
to `data/zenodo-18303280`, which git ignores.
The record holds one JSON file per screening dataset,
with the screening order of each simulated review and the decisions of each stopping method.
Files whose MD5 checksum matches the record are skipped,
so rerunning the task completes or repairs a partial download.

`mise run calibrate` fits the Lehmann, binormal and binormal-mixture ROC curves of `theory.py`
to each screening order after its 500-record random start,
with one hard-to-find AUC shared by all rankings.
It writes the fits per ranking to `calibration/fits.csv`
and the summed log-likelihood for each shared hard-to-find AUC to `calibration/hard_auc_profile.csv`.

`mise run validate` screens each order after its random start with the buscar criterion
and compares the stopping point and the point of reaching the target recall
with 200 simulated reviews per fitted curve, at target recalls of 80–99% and 95% confidence.
It writes the comparison per ranking to `calibration/stops.csv`
and its summary per curve and target recall to `calibration/stops_summary.csv`.

Repke, T., Tinsdeall, F., Danilenko, D., Graziosi, S., Müller-Hansen, F., Schmidt, L., Thomas, J. and van Valkenhoef, G. (2026).
Don't stop me now, 'cause I'm having a good time screening:
Evaluation of stopping methods for safe use of priority screening in systematic reviews.
*Cochrane Evidence Synthesis and Methods*.
https://doi.org/10.1002/cesm.70068

The JS tests compare `web/calc.mjs` and `web/sim.mjs` with reference values
in `tests/fixtures/theory.json`, written by the Python implementation.
