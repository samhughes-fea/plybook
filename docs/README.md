# Documentation

The documentation of plybook is its site, <https://samhughes-fea.github.io/plybook/>,
built from the Markdown in this folder and the docstrings. This file is a map of the
folder; it is not part of the site.

| Path | Holds |
|---|---|
| `index.md` | The landing page |
| `u/` | U manual: use (installation, scope) |
| `r/` | R manual: reference theory, one derivation per document; R0 holds the notation and bibliography |
| `v/` | V manual: validation, the evidence for each R document and the tests that keep it |
| `references.bib` | The bibliography, printed once in R0 |
| `d/` | D manual: development (workflow, plan) |
| `api/` | API reference pages, generated from the docstrings by autodoc |
| `decisions/` | Decision records of this repository |
| `plan.md` | The plan doc, updated in every pull request |
| `conf.py` | Sphinx configuration |

Build it locally:

```bash
pip install -e ".[docs]"
sphinx-build -W --keep-going -b html docs docs/_build/html
```

The rules for writing the manual are in the shared
[documentation standard](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/documentation.md).
