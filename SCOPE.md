# Scope

**Type: tool** ([repository types](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/repo-types.md)),
layer 3 of the suite: it imports laminate-constitutive-model, and the tools above it
take its laminates.

`plybook` is the ply book of a composite blade: which plies exist, what each is
made of, in what order they stack, and where each one starts and stops by the
design rules. It turns that book into the laminate of every element and wall the
geometry kernel names.

## In scope

- Ply definitions: name, material card, ply thickness, fibre angle (about e1 of
  the kernel's E frame, constant or varying along the span), stacking sequence,
  structural or non-structural (core, bond: mass only).
- Ply groups and drop design rules: staggered drop schedules (which ply drops
  first, on which face), ramp ratio, plies dropped per step, minimum ply width,
  balance and symmetry checks. The result is a set of named ply extents (span
  window, arc window, thickness, stack position) handed to the kernel to place.
- Readers of published layups: the material and fibre-orientation half of a
  windIO `layers` table, and parametric ply groups. The geometric half of the same
  table (arc anchors, thickness) is read by the kernel, layer by layer, under the
  same names.
- Binding: the ordered layer keys and thicknesses the kernel reports per shell
  element (`ShellMesh.layers`, `layer_thicknesses`) or per section wall become a
  laminate-constitutive-model `Laminate`, with a check that the thicknesses agree.
- Laminate maps and callbacks in the shapes shell-fem, anisotropic-section-model
  and 1d-fem already accept.
- Ply book reports: ply table (area, mass, element count), drop locations and
  design-rule checks.

## Out of scope

plybook holds no blade or material data and no results: every blade, layer table and
material card is an input, and the files stay in the databases they came from.


| Topic | Where it belongs |
| --- | --- |
| Where a ply lies on the blade, in metres: arc bands placed on sections, span windows, ramps, mesh lines at drops | [implicit-geometry-kernel](https://github.com/samhughes-fea/implicit-geometry-kernel) |
| Ply and laminate constitutive behaviour: Q, ABD, through-thickness theories, failure | [laminate-constitutive-model](https://github.com/samhughes-fea/laminate-constitutive-model) |
| Measured coupon data and fitted material cards | a materials database (passed in as data) |
| The design-ply materials that come with a published blade | that blade's definition in a blade database (passed in as data) |
| Blade definitions, including their windIO layer tables | a blade database (passed in as data) |
| Shell models, element ply assignment on meshes that are not the kernel's | [shell-fem](https://github.com/samhughes-fea/shell-fem) (its own `Layup`) |
| Section stiffness and beam models | [anisotropic-section-model](https://github.com/samhughes-fea/anisotropic-section-model), [1d-fem](https://github.com/samhughes-fea/1d-fem) |
| Solver cards (PCOMP, Z0, THETA) | the orchestrator, which writes the decks |
| Which ply book and which material source a run uses | the orchestrator, which composes the run |
| Importing plybook from a solver or section tool | never: shell-fem, anisotropic-section-model and 1d-fem take plybook's laminates through the maps and callbacks they already accept |

## Deciding whether something belongs here

Ask in order:

1. Is it measurable in metres or radians without knowing which ply is there? It
   is geometry: implicit-geometry-kernel.
2. Is it how a ply or laminate behaves at a point? laminate-constitutive-model.
3. Is it which ply is where, what it is made of, or a rule about how plies are laid
   up and dropped? Here.

The line was drawn by the maintainer on 2026-12-04
([decision 0001](docs/decisions/0001-ply-book-not-band-shapes.md)).
