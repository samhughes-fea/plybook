# 0004. How the ply book serves the generalised section model

*Decided by the maintainer on 2026-12-12 (issue #40). Choice 4's exclusion of the ply count
is superseded by [0005](0005-ply-book-sets-thickness.md).*

**Decision.** The section model's generalised section takes its plies from the ply book
through the hooks the tools already accept, under five choices:

1. **Angle rules are the kernel's to evaluate.** A fibre angle that is not a constant or a
   law of span (fixed to a reference direction on the surface, or a geodesic from a start
   line) is a rule type the kernel defines and `LayerExtent` carries. The kernel reports
   the angle with each element's and segment's layers, and the tools pass it on as
   `laminate_for(keys, thicknesses, z, angles=)`. plybook binds the angle it is given.
2. **Drops are named by the kernel's drop stations, not by topology events.** The kernel's
   `drop_stations` gives the layer keys that start or stop at each station. Topology events
   stay about runs (webs, caps, ribs).
3. **The section model's solid engine takes per-segment laminates** (`layers` and
   `laminate_for`, as `from_layered_cut` does). plybook builds no per-wall laminate for it:
   a wall's stack changes along the wall where plies drop, and the section model's per-wall
   type would need an import of the section model.
4. **The design-variable map is plybook's.** The parameters design moves are ply-group
   parameters (start, end, drop spacing, angle), so plybook gives their rates on each layer
   key's thickness and angle; 1d-fem chains the section model's derivatives onto them. The
   ply count is a whole number and is not a design variable here.
5. **A ply stiffness not monoclinic about z is refused in `PlyDefinition`,** naming the
   ply, because laminate-constitutive-model's `Ply` refuses it later with less context.
   Support for a fully anisotropic ply in a laminate is asked of
   laminate-constitutive-model only when a real material needs it.

**Why.** A check of every hand-off at kernel v0.9.11, laminate-constitutive-model v0.9.0,
the section model v0.20.0, shell-fem e10a76f and plybook v0.2.0 found that
`PlyBook.laminate(keys, thicknesses, z)` already fits shell-fem's `build_layered` and the
section model's `from_layered_cut`, so the gaps are in angle rules, in the solid engine's
route and in naming. Rule 16 puts directions on the surface with the kernel, rule 18 keeps
plybook from importing the section model, and an optional `angles=` keyword keeps every
caller of `laminate_for` working.

**Follows.**

- Plan steps P7 to P10 ([plan](../plan.md)).
- Laminate-constitutive-model's general material is an `AnisotropicProperties3D` inside a
  `MaterialCard`, and expansion stays on the card (`MaterialCard.hygrothermal`): a ply gets
  no expansion field of its own.
- The kernel, the section model and 1d-fem each record their side of choices 1 to 3 in
  their own repositories.
