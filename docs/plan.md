# Plan

The ply book moves here from tidalshell (`wind`), where it was written before the
suite was split into tools. Each step is a pull request; a step in another
repository is released there before the next step here depends on it.

| Step | Repository | Work | Depends on | State |
|------|------------|------|------------|-------|
| P0 | plybook | Repository, scope, rules, decision 0001, CI | — | Done |
| P1 | implicit-geometry-kernel | Layer extents: named bands (host, arc window, span window, thickness, stack position) placed on sections and the shell mesh; `ShellMesh.layers` and `layer_thicknesses` at ply granularity; cut walls carry their layers; `drop_stations`; windIO arc and thickness per layer; a decision record amending kernel decision 0016 | — | Shell mesh in review (kernel #197, decision 0028); section walls and windIO arcs to do |
| P2 | plybook | `PlyDefinition`, `PlyBook` (name to material card, angle about the kernel's E e1, structural flag), `PlyBook.laminate(keys, thicknesses, z)` | laminate-constitutive-model 0.5.0 | In review |
| P3 | plybook | Ply groups and drop rules (stagger, ramp ratio, plies per step, minimum width) producing kernel ply extents; ported from tidalshell `PlyGroup` and `WallLaminate` with their tests | P1 released | To do |
| P4 | plybook | windIO reader for the material and fibre-orientation half of `layers`; parametric book from ply groups; golden stacks on two public reference blades checked against tidalshell's current stacks | P2, P3 | To do |
| P5 | plybook | Laminate maps and callbacks for shell-fem (`laminate_of`), anisotropic-section-model and 1d-fem (`laminates`); ply table and drop reports | P4 | To do |
| P6 | tidalshell | Build PCOMPs from kernel layers and plybook laminates; delete the layups in `composite/materials.py`, `composite/laminate.py` and `geometry/stacks.py` | P5 released | To do |

Not here: mesh tags, material axes and the buoyancy and added-mass centres also
leave tidalshell, but to the kernel and 1d-fem.
