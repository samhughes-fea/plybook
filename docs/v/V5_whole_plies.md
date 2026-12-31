# V5 · windIO layer thickness as whole plies

## Scope

Checks [R5](../r/R5_whole_plies.md): the count (R5.1), the ply windows and their
crossings (R5.2)–(R5.3), the error bound (R5.4), the thickness ratio (R5.5), stack
positions, continuous and vanishing layers, layers of one ply that share their rounding (R5.6, R5.7), and the kernel placing the result.

## Method

Kernel layer extents in the shape `blade.layer_extents_from_windio` returns, with a table-law
thickness, are counted against hand-worked answers. The whole-ply extents are then
placed on a two-station NACA 24xx kernel blade, without and with a drop rule, and the
kernel's drop stations and shell mesh layers are read back.

## Results

| Check | Result |
|---|---|
| 4.2 mm plateau ramping to 1.3 mm, 1 mm plies: four plies, ends at the half-ply crossings | to $10^{-12}$ m |
| Every ply's thickness, host and arc window; kernel `check_layer_extents` | exact; no problems |
| Positions: shortest ply at the layer's place, ply 1 outermost, below the next layer | as derived |
| Largest difference from the file | 0.5 mm $= t_p/2$, the bound (R5.4) |
| Thickness ratio against the hand integral | to $10^{-12}$ relative |
| Layer with no `ply_thickness` | unchanged, reported continuous |
| Layer under half a ply somewhere, also one that tapers straight to nothing | reported as vanishing, where ply 1 does not cover the span |
| Layer that thins and regrows | ply 2 in two windows, unique names |
| Constant thickness; a law read by sampling | three full-length plies; ends at 0.25, 0.75, 1.25, 1.75 m |
| Half a ply over 0 to 19 whole plies, for nine ply thicknesses; $10^{-6}$ ply below a half | always up; down |
| Two faces of one ply, eight pairs of thicknesses worked by hand | the plies of each face, exact |
| Two faces tapering at different rates, 600 span positions | wall within $t_p/2$ of the file, each face within $t_p$; the same with one extent per layer |
| Two equal faces tapering from 2 plies to 1 | odd total from 1.75 to 1.25 plies a face, reported once; every ply in one piece |
| An inner layer narrower than the outer one, and the reverse | the wider keeps its own count, the wall nearest on both sides of the edge |
| A sliver beside a wide band, two slivers side by side, narrow bands that overlap a little | as each layer rounded alone, exact |
| A sliver inside a wider sliver, given in either order | the wider keeps its own count |
| A wall whose two faces come to one ply | one row, naming the face with no ply, also where that face rounds to nothing on its own |
| Another material, angle, ply thickness, wall, or no band covering the other | as each layer rounded alone, exact |
| Two faces on the kernel's shell mesh | each element's plies, exact; total to $10^{-12}$ relative |
| Unknown ply; extent with no span window | refused, naming them |
| Kernel `drop_stations` of the result | the ply ends, without and with a drop rule |
| Kernel shell mesh: elements in the band carry whole 1 mm plies, one key each | exact (no rule) |

The checks of split layers are of the equations: the reference is (R5.6) and (R5.7) worked by hand, or the
file's total. The bounds are those of the derivation, with $10^{-9}$ m for round-off.

## Conservation on made-up layouts

Kind of evidence: numerics. 200 made-up walls hold up to five layers of one ply, up to two of another and a core, in
any order. Bands are the same, side by side or one inside the other. Layers are level, taper to nothing, or
hold whole and half plies, and several start or stop at one station. The reference is the design: the sum of the
layers' own thicknesses at 175 points of each wall.

| Check | Tolerance, and why |
|---|---|
| The plies of one kind at a point hold the design's total | half a ply, the bound of (R5.4) and (R5.6), and $10^{-9}$ ply for round-off |
| Each layer is within one ply of its own thickness | one ply, the bound of (R5.7) |
| No ply lies twice at a point, and a core keeps its thickness | exact |
| A layer that gains or loses a ply to its wall's total has a `splits` row with its count there, a layer with no ply is reported as vanishing, and `max_difference` holds everywhere | exact |
| The total does not change with the order the layers are listed in, or with which of them is the outer one | exact |
| On a cap that a web splits, a drop rule keeps every ply and its span window, and leaves each some width where the cap is split | exact |

The bound of half a ply holds for the wall's total. Counted layer by layer from the outer face, the running total can be
further off, because (R5.7) gives a layer up to a ply more or less than its own thickness: up to 1.3 plies in a
sample of 400 such walls. Checks of a single layer should use one ply.

The tests fail on the code before PB-006 and PB-008 were fixed.

## A published ply schedule

Kind of evidence: published study. {cite:t}`bir2011`, Table 3, give the thickness their design of a tidal turbine
blade needs of four laminates at 74 stations (skin, trailing edge core, unidirectional, box core), and the whole plies
they chose for it. An opt-in test rebuilds the plies from the design thicknesses and compares:

| Check | Reference | Tolerance, and why |
|---|---|---|
| Plies at each station, rounded up as the study does | the study's ply count | none, except where the printed thickness is within 0.005 mm of a whole number of plies. Table 3 prints 0.01 mm, so it does not say on which side the thickness lay, and either count is taken |
| Where plies start and stop | the number that do between two stations is the change of the study's count | none; the study gives no position between its stations |
| Plies by (R5.1) itself | the study's count, or one ply less just where the last ply is less than half needed | as the first row |

The study rounds up, because its thickness is the least the blade's strength and buckling allow. plybook rounds to
the nearest. The nearest whole number to $T/t_p + \tfrac12$ is $T/t_p$ rounded up, so the test gives plybook half
a ply more to compare the two. **A design thickness that is a minimum needs that half ply added before
`whole_ply_extents`**, which can otherwise leave the laminate up to half a ply under it.

The report is free to read but not openly licensed, so its table is not in this repository, and neither is
anything computed from it. The test's docstring says how to give it a local copy. It skips without one, as in CI.

## Against pyNuMAD

Kind of evidence: code to code. Sandia's pyNuMAD also turns a windIO layer's thickness into the nearest whole number of
plies. The opt-in test of [V3](V3_windio_book.md) compares the plies of every layer at every span station that both the
layer's table and pyNuMAD's own grid hold, on the same six files.

| Check | Tolerance, and why |
|---|---|
| The number of plies whose span window holds the station, against pyNuMAD's count | none: both are whole numbers |
| The same, where the layer is a whole number of plies and a half | either neighbour: plybook's count changes just there, and pyNuMAD rounds a half to the even number |

Each layer is rounded on its own here, as pyNuMAD does. The sharing between layers (R5.6, R5.7) and where a ply stops
between stations are not compared.

## Limits

- The kernel release that CI installs does not report layers on the pieces of a split cap, so there the plies are checked
  as extents and not on the mesh.

Synthetic layers only, in CI. Running it on published blades is the orchestrator's
global check, which compares the plies with the file's thickness
([decision 0003](../decisions/0003-public-blade-checks-opt-in.md)).

## In CI

`tests/test_whole_plies.py`, `tests/test_rounding_conserves.py`. Not in CI: `tests/test_published_schedule.py`, which
needs a local copy of the report, and `tests/test_code_to_code_windio.py`, which needs pyNuMAD.
