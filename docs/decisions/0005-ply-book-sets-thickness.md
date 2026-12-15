# 0005. The ply book sets every layer's thickness

*Decided by the maintainer on 2026-12-12 (issue #46). Supersedes choice 4 of
[0004](0004-generalised-section-model.md).*

**Decision.** Every layer thickness the kernel places comes from plybook: how many plies
of which book ply, and the span window of each. The kernel places the bands (host, arc
window, stack position) and sums the plies it is given; it does not decide a thickness.
This holds on every path:

1. **windIO blades.** plybook reads the thickness half of a windIO layer as well as its
   material and angle. Where the layer's book ply has a `ply_thickness`, the file's
   thickness law becomes whole plies: the ply count at each span sample is the nearest
   whole number of plies, ply `k` lies where that count is at least `k`, and its ends are
   drop stations, staggered by a `DropRule` when one is given. Each ply keeps the band
   the kernel placed (host, arc window, stack position) and the layer's key. The
   difference between the whole plies and the file's thickness is reported per layer,
   never hidden. A layer whose ply has no `ply_thickness` (a core, a bond) keeps the
   file's continuous thickness and is listed in that report as not made of whole plies.
2. **Parametric layups.** Ply groups (`PlyStack`, `DropRule`) are how a layup is
   written; the orchestrator's own ply-group and wall-laminate code moves here in plan
   P6, as decision 0001 said.
3. **Design.** A ply group's size is a design variable. During design it is the group's
   thickness, `n * ply_thickness`, made continuous, and the design-variable map gives
   each layer key's thickness rate with respect to it, beside start, end, drop spacing
   and angle. A design is rounded to whole plies by the same rule as a windIO layer, and
   the rounding is reported. This replaces 0004's "the ply count is a whole number and
   is not a design variable here".

**Why.** Decision 0001 put the ply book, its extents and their thickness here. Since
then the windIO path has sent the file's thickness straight to the kernel, the
orchestrator has kept its own layups, and 0004 left the ply count out of design, so
plybook bound thicknesses that something else decided and its drop rules drove no run.
Thickness is the main thing a layup designer changes; it needs one home, and it is the
ply book's.

**Follows.**

- SCOPE.md says plybook sets every layer's thickness and reads the thickness half of a
  windIO layer.
- Plan P11 turns windIO layer thickness into whole plies. It needs no kernel change:
  plybook takes the kernel's windIO extents and returns one extent per whole ply, with
  the kernel's band and plybook's thickness and span window. Its derivation and evidence
  go in R5 and V5 in the same pull request.
- Plan P10 adds group thickness to the design-variable map; plan P6 moves the
  orchestrator's parametric layups onto `PlyStack`.
- The orchestrator's comparison of stacks (decision 0003) will show the rounding to
  whole plies against the file's continuous thickness. That difference is expected and
  is the one plybook reports.
- If the kernel later places a windIO band without a thickness, plybook hands it its
  plies directly; until then it replaces the thickness of the kernel's extents.
