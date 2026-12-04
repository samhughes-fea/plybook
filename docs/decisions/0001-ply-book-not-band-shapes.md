# 0001. plybook owns the ply book; the kernel places the bands

*Decided by the maintainer on 2026-12-04.*

**Decision.** The ply book of a blade lives here: ply definitions, materials,
fibre angles, stacking order, drop and stagger design rules, and the laminate of
each element and wall. Where each ply lies on the blade, in metres, stays with
implicit-geometry-kernel: plybook hands it named ply extents (span window, arc
window, thickness, stack position) and the kernel places them on its sections and
mesh, reporting the ordered layer keys and thicknesses per element and wall.

**Why.** The ply book had grown inside the orchestrator (tidalshell), which must not
compute geometry or laminates. Splitting it between the kernel and
laminate-constitutive-model would have spread one concept over two repositories
with different purposes. A dedicated repository keeps every ply concept in one
place, gives design rules, reports and future optimisation one home, and lets
layups change on their own cadence. Placing bands on sections is geometry the
kernel already does, so leaving it there avoids a second geometry model.

**Follows.**

- The kernel gains layer extents (an amendment to its decision 0016) and reports
  layers at ply granularity. laminate-constitutive-model gains nothing.
- shell-fem, anisotropic-section-model and 1d-fem keep their laminate maps and
  callbacks; plybook supplies them, so none of them imports plybook.
- tidalshell's `composite/materials.py` layups, `composite/laminate.py` and
  `geometry/stacks.py` move here and are deleted there.
- shell-fem's mesh-level `Layup` stays for meshes that do not come from the kernel.
