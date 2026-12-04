# D1 · Workflow, tests and documentation

## Tests

```bash
pip install -e ".[dev]"
pip install -r requirements/lint.txt
ruff check .
mypy
pytest -q
```

`.github/workflows/tests.yml` calls the suite's shared test workflow
([ci](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/ci.md)): lint, the type check, the
tests on Python 3.11 to 3.13 and a clean wheel install. Its values (Python versions,
the laminate-constitutive-model pin) are plybook's entry in the guidelines' `repos.yml`.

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

What plybook owns is in [`SCOPE.md`](https://github.com/samhughes-fea/plybook/blob/main/SCOPE.md). Its place among the
other tools is its `layer` in the guidelines'
[`repos.yml`](https://github.com/samhughes-fea/repository-guidelines/blob/main/repos.yml), under the shared
[architecture](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/architecture.md#across-the-suite) rules.
