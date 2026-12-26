# Plan

The ply book moves here from the orchestrator, where it was written before the
suite was split into tools. Each step is a pull request; a step in another
repository is released there before the next step here depends on it.

| Step | Repository | Work | Depends on | State |
|------|------------|------|------------|-------|
| P0 | plybook | Repository, scope, rules, decision 0001, CI | — | Done |
| P1 | implicit-geometry-kernel | Layer extents: named bands (host, arc window, span window, thickness, stack position) placed on sections and the shell mesh; `ShellMesh.layers` and `layer_thicknesses` at ply granularity; cut walls carry their layers; `drop_stations`; windIO arc and thickness per layer; a decision record amending kernel decision 0016 | — | Done. Shell mesh (kernel #197, decision 0028), windIO skin and cap layers (kernel #199), metric layer edges, host widths and partial layers (kernel #217, decision 0031) in kernel 0.9.9; windIO web layers (kernel #251) and section walls carrying their layers (`blade.cut_layer_assignment`, kernel #253) in kernel 0.9.10 |
| P2 | plybook | `PlyDefinition`, `PlyBook` (name to material card, angle about the kernel's E e1, structural flag), `PlyBook.laminate(keys, thicknesses, z)` | laminate-constitutive-model 0.5.0 | Done (0.1.0) |
| P3 | plybook | Ply groups and drop rules (stagger, ramp ratio, plies per step, minimum width) producing kernel ply extents; ported from the orchestrator's `PlyGroup` and `WallLaminate` with their tests | P1 released | Done: span schedule (0.1.0) and drop rules (#16, released in 0.2.0: `DropRule`, `Stagger`, `PlyStack.extents(rule=, geo=)`, stagger and span-drop reports; matches the orchestrator's `WallLaminate` stagger to 1e-12) on kernel 0.9.9, now a required dependency pinned by tag; R4 and V4 written in P7 |
| P4 | plybook | Book from the material and fibre-orientation half of a windIO `layers` table, handed in as loaded data (plybook reads no database); an opt-in check on the open blades of a blade database checkout that commits nothing; the comparison with the orchestrator's current stacks is the orchestrator's global check ([decision 0003](decisions/0003-public-blade-checks-opt-in.md), superseding 0002) | P2, P3 | Done: windIO book (#31, on laminate-constitutive-model 0.8.0); opt-in public-blade check (#32, #33); stack comparison handed to the orchestrator |
| P5 | plybook | Laminate maps and callbacks for shell-fem (`laminate_of`), anisotropic-section-model and 1d-fem (`laminates`); ply table and drop reports | P4 | Done: `PlyBook.laminate` is the `laminate_for(keys, thicknesses, z)` the tools take (shell-fem `build_layered`, the section model's `from_layered_cut`; 1d-fem places nodes at the drops with `breaks`); `ply_table`; U3. `from_layered_cut` is released in the section model 0.20.0; a 1d-fem beam whose sections take per-segment laminates waits for 1d-fem to take it (P7 to P10 below) |
| P6 | orchestrator | Build PCOMPs from kernel layers and plybook laminates; write its parametric layups as plybook ply groups (`PlyStack`, `DropRule`) so their thickness comes from the ply book ([decision 0005](decisions/0005-ply-book-sets-thickness.md)); take windIO layer thickness through P11; delete its own layup and stack code | P5 released; P11 released for windIO blades | To do |
| P7 | plybook | Catch-up for the generalised section model, in two pull requests: R and V documents for ply groups and drop rules; the kernel pin moves to a release with `cut_layer_assignment`; a check that every drop key reaches the kernel's mesh and cut layer reports at its station, and that `drop_stations` agrees with the kernel's | P1 | Done: kernel pin (#43); R4, V4 and the drop-key check (#45), which found implicit-geometry-kernel #288 |
| P8 | plybook | General ply materials: the laminate-constitutive-model floor moves to the release with `AnisotropicProperties3D` and the full expansion tensor; a general card binds as an orthotropic one does and its expansion reaches the laminate from the card (no expansion field on the ply); `PlyDefinition` refuses a stiffness that is not monoclinic about z, naming the ply ([decision 0004](decisions/0004-generalised-section-model.md)) | laminate-constitutive-model release after 0.9.0 | Waiting on that release |
| P9 | plybook | Angle rules the kernel evaluates: a ply's angle fixed to a reference direction on the surface, or a geodesic from a start line, handed over with the ply's extent; `PlyBook.laminate(keys, thicknesses, z, angles=)` binds the angles the kernel reports per element or segment; constant and span-law angles bind as today ([decision 0004](decisions/0004-generalised-section-model.md)) | Kernel: a fibre-rule type on `LayerExtent` and angles in the layer reports; shell-fem and the section model pass `angles=` | Done: binding (`laminate(..., angles=)`, #61); `PlyDefinition(fibre=)` handed to the kernel on every extent of the ply (#62); kernel rules and `ShellMesh.layer_angles` (kernel #421). Left: cut-segment angles (kernel) |
| P10 | plybook | Design-variable map: for each ply-group parameter design moves (start, end, drop spacing, angle, and the group's size as its thickness `n * ply_thickness` made continuous), the rate of each layer key's thickness and angle per element or segment, named as the section model names its layup parameters; an extent edge's rate from the cut's layer shares, not by differencing; a design rounded back to whole plies by P11's rule, with the rounding reported ([decision 0004](decisions/0004-generalised-section-model.md), choice 4 superseded by [decision 0005](decisions/0005-ply-book-sets-thickness.md)) | The section model's layup derivatives released; laminate-constitutive-model layup derivatives (L4) released | Waiting on those releases |
| P11 | plybook | windIO thickness as whole plies: from the kernel's windIO extents and the book, one extent per whole ply (the kernel's band and stack position, the layer's key, plybook's thickness and span window); the ply count at each span sample is the nearest whole number of the book ply's `ply_thickness`, and each ply's ends are drop stations, staggered by a `DropRule` when given; a report per layer of the difference from the file's thickness, and of the layers kept continuous because their ply has no `ply_thickness`; R5 and V5 ([decision 0005](decisions/0005-ply-book-sets-thickness.md)) | P4; the pinned kernel (0.9.14; no kernel change) | Done: `whole_ply_extents` (ply ends at the half-ply crossings of the file's thickness, optional `DropRule` stagger, or one stepped extent per layer with `per_ply=False`, `WholePlies.report`), R5, V5 |

Each step that adds a computation adds its derivation to the R manual and its evidence
to the V manual in the same pull request. P2 is covered by [R1](r/R1_binding.md) and
[R2](r/R2_ply_count_and_mass.md), checked in [V1](v/V1_binding.md) and
[V2](v/V2_ply_count_and_mass.md), P4 by [R3](r/R3_windio_book.md) and
[V3](v/V3_windio_book.md), P3 by [R4](r/R4_ply_groups_and_drop_rules.md) and
[V4](v/V4_ply_groups_and_drop_rules.md). P11 adds R5 and V5.

P7 to P10 serve the section model's generalised section (spectrum, mode bases and loads
on its solid engine). Three pieces of that work belong to other repositories and are
not steps here: the section model's solid engine takes per-segment laminates
(`layers` and `laminate_for`, as `from_layered_cut` does); 1d-fem's blade jobs take
`from_layered_cut`; and the kernel reports the layer keys of each drop station and a
layer report at any point along a wall. plybook binds a point's stack with
`PlyBook.laminate` as it binds a segment's, so a point binding needs no step here.

Not here: mesh tags, material axes and the buoyancy and added-mass centres also
leave the orchestrator, but to the kernel and 1d-fem.

Releases: 0.1.0 (2026-12-05) ships P2 and the span schedule of P3; 0.2.0 (2026-12-11) ships the drop rules of P3, the windIO book of P4 and the ply table.
