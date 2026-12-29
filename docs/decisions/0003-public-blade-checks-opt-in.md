# 0003. Public-blade checks are opt-in and commit nothing; the stack comparison is the orchestrator's

*Decided by the maintainer on 2026-12-09. Supersedes [0002](0002-golden-stacks-as-committed-fixtures.md).*

**Decision.** plybook commits no stacks, fixtures or other numbers computed from a
reference blade, public or private. Its check on public blades is an opt-in test,
marked `private_data`, that reads the blade database checkout through
`REFERENCE_BLADES_DIR` (or `reference_blades/` in this repository's root, git-ignored)
and skips when neither is there. The comparison of plybook's book plus the kernel's
layer extents against the orchestrator's current stacks, which plan step P4 called
the golden stacks, is part of the orchestrator's global verification and validation.

**Why.** The shared rule G-0026 makes the reference blade database the only home of blade data:
a tool reads a checkout at run time, compares with published numbers there, and never
commits numbers, golden values, tables or figures computed from database files. A
fixture exported from a public blade, as 0002 planned, is such a copy. Comparing two
implementations of the same stacks is a cross-tool check, which the shared
verification standard (G-0024) puts in the orchestrator; plybook running the
orchestrator would also invert the import direction.

**Follows.**

- `tests/test_windio_reference_blades.py` walks the catalogue's open blades that have a
  windIO input and a structural `layers` table. It checks behaviour, not values: each
  material becomes a card or is refused with a `ValueError` naming it; where every
  material a layer uses becomes a card, the book holds one ply per layer under the
  layer's name, one card per material, and a finite angle along the span; otherwise
  the book is refused naming the material. It names no blade.
- Synthetic fixtures stay allowed: `tests/golden/wall_stagger.json` and the entries in
  `tests/test_windio.py` are inputs made up, or rounded from the public source cited there, not database data.
- Data problems the opt-in test finds in a blade file are reported to the blade database
  and fixed there, not worked around here.
