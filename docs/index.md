# plybook

The ply book of a composite blade: which plies exist, what each is made of, in what
order they stack, and where each starts and stops by the design rules, bound to the
layers the geometry kernel places as laminate-constitutive-model laminates.

The documentation follows the suite's shared
[documentation standard](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/documentation.md):
**U** says how to use the package, **R** derives what it computes, **V** is the
evidence that it computes it correctly, and **D** records how it is developed.

## Start here

- **Turn a layer list into a laminate:** [installation](u/U0_installation.md), the
  binding and its frames [R1](r/R1_binding.md), the evidence [V1](v/V1_binding.md),
  then `PlyBook.laminate` in the [API reference](api/index.md).
- **Check a layer's ply count or a stack's mass:** [R2](r/R2_ply_count_and_mass.md) and
  [V2](v/V2_ply_count_and_mass.md).

How plybook fits with the other tools of the suite, and what it must never hold, is
in the shared [repository types](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/repo-types.md)
and [architecture](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/architecture.md#across-the-suite)
standards; its layer is its entry in the guidelines'
[`repos.yml`](https://github.com/samhughes-fea/repository-guidelines/blob/main/repos.yml).

```{toctree}
:maxdepth: 2

u/index
r/index
v/index
d/index
```
