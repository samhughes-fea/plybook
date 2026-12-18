# V5 · windIO layer thickness as whole plies

## Scope

Checks [R5](../r/R5_whole_plies.md): the count (R5.1), the ply windows and their
crossings (R5.2)–(R5.3), the error bound (R5.4), the thickness ratio (R5.5), stack
positions, continuous and vanishing layers, and the kernel placing the result.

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
| Layer under half a ply somewhere | reported as vanishing |
| Layer that thins and regrows | ply 2 in two windows, unique names |
| Constant thickness; a law read by sampling | three full-length plies; ends at 0.25, 0.75, 1.25, 1.75 m |
| Unknown ply; extent with no span window | refused, naming them |
| Kernel `drop_stations` of the result | the ply ends, without and with a drop rule |
| Kernel shell mesh: elements in the band carry whole 1 mm plies, one key each | exact (no rule) |

## Limits

Synthetic layers only, in CI. Running it on published blades is the orchestrator's
global check, which compares the plies with the file's thickness
([decision 0003](../decisions/0003-public-blade-checks-opt-in.md)).

## In CI

`tests/test_whole_plies.py`.
