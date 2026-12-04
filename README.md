# buscar

This repository holds the buscar stopping criterion for prioritised screening in systematic reviews
(Callaghan & Müller-Hansen 2020) and the site built on it.

| Directory | Contents |
|---|---|
| [`site/`](site/) | The site at https://pik-ecs.github.io/buscar/ and the simulations behind its numbers |
| [`js/`](js/) | The criterion as a JavaScript package with no dependencies, used by the site |

## Development

Node, uv, Biome and TypeScript are pinned in `mise.toml`, with checksums in `mise.lock`.
`mise.toml` also defines the tasks, which `mise tasks` lists and the site's README describes.
`mise run test` runs the tests of every project,
and `mise run lint` runs the pre-commit hooks on all files.

Each Python project has a `pyproject.toml`, a `uv.lock` and a `.pre-commit-config.yaml`,
with prek, ruff and ty as dev dependencies.
prek runs the root `.pre-commit-config.yaml` on the whole repository,
and each project's config from the project's directory on that directory's files.
The hooks check Python with ruff and ty,
JavaScript and JSON with Biome, configured in `biome.json`,
and the JSDoc types of the JavaScript package with tsc, against `js/tsconfig.json`.
`no-commit-to-branch` stops commits to `main`, which changes through pull requests.
`uv run --project site prek install` installs the hooks in git.

The workflow in `.github/workflows/pages.yml` runs the hooks and the tests on every push and pull request,
installing its tools only from `mise.lock`,
and publishes `site/web/` to GitHub Pages from `main` when they pass.
