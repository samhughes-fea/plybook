# D1 · Workflow, tests and documentation

## Tests

```bash
pip install -e ".[dev]"
pip install -r requirements/lint.txt
ruff check .
mypy
pytest -q
python scripts/snapshots.py   # the public-API snapshot (--update after a deliberate change)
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

## Public-API snapshot

`tests/golden/api.json` lists every name in the package's `__all__` with its call
signature and its public methods' signatures, and `tests/test_api_snapshot.py`
compares the package with it. Adding a name or an optional parameter after the
existing ones passes; removing or changing one fails until it has been deprecated
for a release
([API stability](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/api-stability.md)).
A new public name goes into the snapshot in the pull request that adds it. After a
deliberate change, run `python scripts/snapshots.py --update`, label the pull request
`golden-change` and say why in `CHANGELOG.md`.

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
