# D1 · Workflow, tests and documentation

## Tests

```bash
pip install -e ".[dev]"
pip install -r requirements/lint.txt
ruff check .
mypy
pytest -q
```

`.github/workflows/tests.yml` runs lint, the type check, the tests on Python 3.11 to
3.13 and a clean wheel install for every pull request and every push to `main`.

## Documentation

The site is built with Sphinx from the Markdown under `docs/` and the docstrings:

```bash
pip install -e ".[docs]"
sphinx-build -W --keep-going -b html docs docs/_build/html
```

`.github/workflows/docs.yml` builds it on every pull request with warnings as errors
and publishes it to GitHub Pages from `main` (Settings > Pages > Source must be
"GitHub Actions"). U1 includes `SCOPE.md`, so the scope has one source.

## Boundaries

What plybook owns, and what belongs to the other tools, is recorded in tidalshell's
[`repos.toml`](https://github.com/samhughes-fea/tidalshell/blob/wind/repos.toml) and
[boundaries](https://github.com/samhughes-fea/tidalshell/blob/wind/docs/boundaries.md).
