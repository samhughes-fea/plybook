# Plan

The ply book moves here from the orchestrator, where it was written before the
suite was split into tools. Each step is a pull request; a step in another
repository is released there before the next step here depends on it.

| Step | Repository | Work | Depends on | State |
|------|------------|------|------------|-------|
| P0 | plybook | Repository, scope, rules, decision 0001, CI | — | Done |
| P1 | implicit-geometry-kernel | Layer extents: named bands (host, arc window, span window, thickness, stack position) placed on sections and the shell mesh; `ShellMesh.layers` and `layer_thicknesses` at ply granularity; cut walls carry their layers; `drop_stations`; windIO arc and thickness per layer; a decision record amending kernel decision 0016 | — | Shell mesh done (kernel #197, decision 0028), windIO skin and cap layers done (kernel #199), metric layer edges, host widths and partial layers done (kernel #217, decision 0031); all released in kernel 0.9.9, which plybook requires and pins by tag. Section walls carrying their layers and windIO web layers to do |
| P2 | plybook | `PlyDefinition`, `PlyBook` (name to material card, angle about the kernel's E e1, structural flag), `PlyBook.laminate(keys, thicknesses, z)` | laminate-constitutive-model 0.5.0 | Done (0.1.0) |
| P3 | plybook | Ply groups and drop rules (stagger, ramp ratio, plies per step, minimum width) producing kernel ply extents; ported from the orchestrator's `PlyGroup` and `WallLaminate` with their tests | P1 released | Done: span schedule (0.1.0) and drop rules (#16, unreleased: `DropRule`, `Stagger`, `PlyStack.extents(rule=, geo=)`, stagger and span-drop reports; matches the orchestrator's `WallLaminate` stagger to 1e-12) on kernel 0.9.9, now a required dependency pinned by tag. R and V documents for ply groups and drop rules still owed |
| P4 | plybook | Book from the material and fibre-orientation half of a windIO `layers` table, handed in as loaded data (plybook reads no database); an opt-in check on the open blades of a blade database checkout that commits nothing; the comparison with the orchestrator's current stacks is the orchestrator's global check ([decision 0003](decisions/0003-public-blade-checks-opt-in.md), superseding 0002) | P2, P3 | Done: windIO book (#31, on laminate-constitutive-model 0.8.0); opt-in public-blade check (this change); stack comparison handed to the orchestrator |
| P5 | plybook | Laminate maps and callbacks for shell-fem (`laminate_of`), anisotropic-section-model and 1d-fem (`laminates`); ply table and drop reports | P4 | Done: `PlyBook.laminate` is the `laminate_for(keys, thicknesses, z)` the tools take (shell-fem `build_layered`, the section model's `from_layered_cut`; 1d-fem places nodes at the drops with `breaks`); `ply_table`; U3. A 1d-fem beam whose sections take per-segment laminates waits for a section-model release with `from_layered_cut` |
| P6 | orchestrator | Build PCOMPs from kernel layers and plybook laminates; delete its own layup and stack code | P5 released | To do |

Each step that adds a computation adds its derivation to the R manual and its evidence
to the V manual in the same pull request. P2 is covered by [R1](r/R1_binding.md) and
[R2](r/R2_ply_count_and_mass.md), checked in [V1](v/V1_binding.md) and
[V2](v/V2_ply_count_and_mass.md). P3's ply groups have no R or V document yet; they
get one with the arc stagger.

Not here: mesh tags, material axes and the buoyancy and added-mass centres also
leave the orchestrator, but to the kernel and 1d-fem.

Releases: 0.1.0 (2026-12-05) ships P2 and the span schedule of P3; 0.2.0 (2026-12-11) ships the drop rules of P3, the windIO book of P4 and the ply table.
