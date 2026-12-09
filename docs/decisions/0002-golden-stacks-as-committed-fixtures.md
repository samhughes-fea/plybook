# 0002. P4's golden stacks are committed fixtures exported from the orchestrator

*Decided by the maintainer on 2026-12-09. Superseded the same day by [0003](0003-public-blade-checks-opt-in.md).*

**Decision.** The golden stacks that plan step P4 checks plybook against are exported
once from the orchestrator's current stacks and committed here as JSON fixtures under
`tests/golden/`, as `tests/golden/wall_stagger.json` was for the drop rules. Each
fixture holds what the test needs and nothing more: the material and fibre-orientation
half of the windIO `layers` table it starts from, the ply book's inputs, and the
expected stacks (ordered ply names, thicknesses and angles per sampled element or
wall), with a `source` line naming the blade and how the numbers were made. Only
public reference blades are used.

**Why.** plybook never reads a database (SCOPE.md), and its tests run in CI on a
public repository with no checkout of one. A committed fixture keeps the check
reproducible without the orchestrator installed, keeps the expected numbers under
review like any golden number (shared rule 7, the `golden-change` label), and was
already shown to work for the wall-laminate stagger, which plybook matches to 1e-12.
Running the orchestrator from plybook's tests would invert the import direction.

**Follows.**

- The export script lives with the orchestrator, not here; plybook's fixture records
  its `source` in words, naming no private repository.
- Inputs and expected stacks come from public windIO blades only. A private blade's
  stacks never enter this repository.
- When the orchestrator's stacks change on purpose before P6, the fixture is
  re-exported in a pull request labelled `golden-change`; after P6 plybook is the
  source and the fixture moves only with plybook's own changes.
- The kernel's windIO arc convention fix for blunt trailing edges (its BG-080) moves
  where layers sit, not which plies a layer holds; fixtures that also compare
  thicknesses per element are exported after that fix is released.
