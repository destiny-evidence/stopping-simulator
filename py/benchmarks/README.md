# Benchmarks

The benchmarks are pytest tests using the `benchmark` fixture from pytest-benchmark,
installed by the `bench` dependency group.
They sit outside `testpaths`, so a plain `pytest` and CI do not run them.
A full run takes about two minutes.

Save a baseline on `main`, then compare a branch against it on the same machine:

```sh
git switch main
uv run --group bench pytest benchmarks --benchmark-save=main
git switch <branch>
uv run --group bench pytest benchmarks --benchmark-compare=main --benchmark-columns=min,median,rounds
```

Saved runs are written to `.benchmarks/<machine>/` as JSON and are not tracked by git.
`uv run --group bench pytest-benchmark compare --columns=min,median` compares saved runs without rerunning them.
Compare the `min` column: the calculations are deterministic, so noise only ever adds time.
