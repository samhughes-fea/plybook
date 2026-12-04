# plybook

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

**Status: new.** The package has no public API yet. The code moves in from the
tidalshell orchestrator in the steps listed in [docs/plan.md](docs/plan.md).

- What belongs here and what does not: [SCOPE.md](SCOPE.md)
- Rules for changing it: [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md)
- Decisions: [docs/decisions](docs/decisions/README.md)
- Manual: https://samhughes-fea.github.io/plybook/ (built from `docs/`)

## Install

```bash
pip install "laminate-constitutive-model @ git+https://github.com/samhughes-fea/laminate-constitutive-model@v0.5.0"
pip install -e ".[dev]"
```

## Licence

MIT, see [LICENSE](LICENSE).
