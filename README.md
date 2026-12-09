# plybook

[![tests](https://github.com/samhughes-fea/plybook/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/samhughes-fea/plybook/actions/workflows/tests.yml)
[![CodeQL](https://github.com/samhughes-fea/plybook/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/samhughes-fea/plybook/actions/workflows/codeql.yml)
[![docs](https://github.com/samhughes-fea/plybook/actions/workflows/docs.yml/badge.svg?branch=main)](https://samhughes-fea.github.io/plybook/)
[![docs audit](https://github.com/samhughes-fea/plybook/actions/workflows/doc-audit.yml/badge.svg?branch=main)](https://github.com/samhughes-fea/plybook/actions/workflows/doc-audit.yml)
[![release](https://img.shields.io/github/v/tag/samhughes-fea/plybook?label=release&sort=semver)](https://github.com/samhughes-fea/plybook/releases)
[![python](https://img.shields.io/python/required-version-toml?tomlFilePath=https://raw.githubusercontent.com/samhughes-fea/plybook/main/pyproject.toml)](pyproject.toml)
[![licence](https://img.shields.io/github/license/samhughes-fea/plybook?label=licence)](LICENSE)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

The ply book of a composite blade: which plies exist, what each is made of, in what
order they stack, and where each starts and stops by the design rules. plybook binds
that book to the layers the
[geometry kernel](https://github.com/samhughes-fea/implicit-geometry-kernel) places on
its sections and shell mesh, and returns
[laminate-constitutive-model](https://github.com/samhughes-fea/laminate-constitutive-model)
laminates for every element and wall.

```
ply book (plybook)  --ply extents-->  kernel places them in metres
        ^                                      |
        |              layer keys + thicknesses per element and wall
        +--------------------------------------+
        |
        v
  Laminate per element / wall  -->  shell-fem, anisotropic-section-model, 1d-fem
```

**Status: early.** `PlyDefinition` and `PlyBook` turn the layer keys and thicknesses the
kernel reports into laminates. Drop rules, the book built from a windIO layer table and the laminate maps move in
from the orchestrator in the steps listed in [docs/plan.md](docs/plan.md).

- What belongs here and what does not: [SCOPE.md](SCOPE.md)
- Rules for changing it: [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md)
- Decisions: [docs/decisions](docs/decisions/README.md)
- Manual: https://samhughes-fea.github.io/plybook/ (built from `docs/`)

## Install

plybook is not on PyPI yet, and neither are the two suite packages it builds on, so
their pins live in `requirements/`: `suite.txt` (laminate-constitutive-model, always
needed) and `geometry.txt` (implicit-geometry-kernel, needed only for ply extents and
drop edges in metres: the `geometry` extra). The kernel loads the system GEOS library
(`apt install libgeos-dev`). From a clone:

```bash
pip install -r requirements/suite.txt
pip install -r requirements/geometry.txt   # only for PlyStack.extents and the drop rules' edges
pip install -e ".[dev]"
```

## Licence

MIT, see [LICENSE](LICENSE).
