# D1 · Workflow, tests and documentation

## Tests

```bash
pip install -e ".[dev]"
pip install -r requirements/lint.txt
ruff check .
mypy
pytest -q
python ../repository-guidelines/shared/public_api.py . --repo plybook   # the public API (below)
```

`.github/workflows/tests.yml` calls the suite's shared test workflow
([ci](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/ci.md)): lint, the type check, the
tests on Python 3.11 to 3.13 and a clean wheel install. Its values (Python versions,
the install step) are plybook's entry in the guidelines' `repos.yml`; the suite pins
themselves live here, in `requirements/suite.txt`.

## Documentation

The site is built with Sphinx from the Markdown under `docs/` and the docstrings:

```bash
pip install -e ".[docs]"
sphinx-build -W --keep-going -b html docs docs/_build/html
```

`.github/workflows/docs.yml` builds it on every pull request with warnings as errors
and publishes it to GitHub Pages from `main` (Settings > Pages > Source must be
"GitHub Actions"). U1 includes `SCOPE.md`, so the scope has one source.

## Public API record

`tests/golden/public-api.json` records every name in the package's `__all__`: a
function's signature, a class's members and attributes, a constant's value. The suite's
shared check compares the code with it, and with `main`
([API stability](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/api-stability.md#checks)).
Adding a name or an optional last parameter passes; removing or changing a name
needs a deprecation first, then the `breaking` label.

A pull request that adds or changes a public name rewrites the record. With a
checkout of the guidelines beside this one, on Python 3.11 (the version CI checks with):

```bash
pip install pyyaml
python ../repository-guidelines/shared/public_api.py . --repo plybook --update
```

## Typing

mypy checks the whole package in the `lint` job, at the levels of the shared
[typing standard](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/typing.md),
set in `pyproject.toml`.

| Level | mypy settings | Modules |
|-------|---------------|---------|
| 3, strict | `disallow_untyped_defs`, `disallow_incomplete_defs`, `check_untyped_defs` | all of `plybook` |
| 2, checked bodies | `check_untyped_defs`, `warn_unused_ignores` | none |
| 1, default | annotated functions only | none |

The package started at level 3, so there is no next step: a new module is written at
level 3 too.

## Boundaries

What plybook owns is in [`SCOPE.md`](https://github.com/samhughes-fea/plybook/blob/main/SCOPE.md). Its place among the
other tools is its `layer` in the guidelines'
[`repos.yml`](https://github.com/samhughes-fea/repository-guidelines/blob/main/repos.yml), under the shared
[architecture](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/architecture.md#across-the-suite) rules.
