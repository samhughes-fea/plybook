# V6 · The design-variable map

## Scope

Checks [R6](../r/R6_design_variable_map.md): the layer rates (R6.1), the station rates
(R6.2)–(R6.5), the edge rates of a staggered stack (R6.6)–(R6.8) and the rounding (R6.9).

## Method

Every rate is compared with a central difference of the quantity itself, rebuilt at the
moved design. The stack has two groups: one whose drops fill its window and one that sets
its spacing.

1. **Layers.** The stack is laid on a cap of a two-station NACA 24xx kernel blade over
   $t = 0.13$ to $0.88$, so its edges fall inside segments. The kernel's layer report of a cut
   is differenced for every variable.
2. **Stations.** The span integral of the bound laminates' $\mathbf A$ and $\mathbf D$, exact
   between stations, is differenced and compared with (R6.5).
3. **Edges.** The stagger's insets are differenced at five stations, for two rules (both
   edges; one edge, two plies per step, widest inside), on a host that never tightens, a
   wide one and a 0.12 m one.
4. **The section model.** Its exact ply derivatives of the $6 \times 6$ section stiffness,
   chained onto the map, are compared with a difference of the rebuilt section.

## Results

| Check | Largest error |
|---|---|
| Thickness rate of 90 layers of the cut, shares 0.47, 0.75 and 1 | $1.1 \times 10^{-14}$ (rates of 0.12 to 0.25) |
| Start, end, spacing and angle on the cut: only the angle changes a layer | exact |
| $d/dx$ of $\int \mathbf A\,dz$ and $\int \mathbf D\,dz$ for start, end and spacing | $5 \times 10^{-11}$ relative |
| Insets, the rule's ramp in force | $2 \times 10^{-12}$ relative |
| Insets, tightened to the host | $1.1 \times 10^{-9}$ relative |
| Insets next to a station where three plies stop together, where (R4.12) governs | within the test's tolerance |
| Section stiffness, stack on a web, size and angle | size $6 \times 10^{-8}$, angle $3 \times 10^{-5}$ relative, both of the order of the difference's own error |
| Rounding 5.6 mm tapering to 2.8 mm with 1 mm plies | 6 plies to 3 over the same 2 m, 0.8 mm largest difference, as worked by hand |
| Rounding whole plies | no change |
| Rounding two faces of one ply on one window, with and without drops (R6.10) | the plies of each face, worked by hand; the total within half a ply at both ends |
| Rounding a short group inside a longer one's window | the longer keeps its own count and the short one takes the rest |
| Groups of other plies, angles or windows that only overlap | as each group rounded alone, exact |
| A cap a web splits: elements reached with `on=`, and a moving edge refused on every piece (R6 section 6) | exact |

Refusals are checked too: a variable the group does not have, a tightened stagger whose
plies would part, elements of one laminate with different rates, and a moving edge in a
partly covered segment.

### Rounding on made-up designs

Kind of evidence: numerics. 600 made-up stacks hold up to four groups of one ply, on windows that are the same, one
inside the other or apart, level or dropping, some at a spacing of their own. The reference is the design's own thickness.

| Check | Tolerance, and why |
|---|---|
| The total just inside both ends of a window that no longer one lies over | half a ply, the bound of (R6.10), and $10^{-9}$ ply for round-off |
| The total just after the start of every window of 1500 further stacks | exact: the nearest whole number to the design's total, or the longer groups' plies where they are more |
| Each group's `max_difference` and `vanishes` hold at 20 random stations | exact, $10^{-12}$ m for round-off |
| The total along the span does not change with the order of equal groups | $10^{-9}$ ply, for round-off |

The total is not checked between the ends of a window, or at the end of one inside a longer group's window: it can miss
by more than half a ply there (R6, section 6). The report gives each group's difference there, and not the total's.

## Limits

- The share of a layer as its edge moves across the wall is not covered: the kernel does not
  report its rate yet, and the map refuses the case.
- On a cap the section model's thickness derivative holds the laminate's offset while the
  rebuilt section moves the stack inward (R6 section 6), so the chained stiffness differs
  there: by up to a quarter in one bending term of the test section. The mass rate agrees.
- The section model check runs where that package is installed and skips in CI.

## In CI

| Check | Tolerance in the test |
|---|---|
| Layer rates against the kernel's report | $10^{-9}$ (`test_layer_rates_match_differences_of_the_kernels_report`) |
| Station rates against a span integral | $10^{-8}$ relative (`test_station_rates_differentiate_a_span_integral`) |
| Inset rates | $10^{-5}$ relative (`test_inset_rates_match_differences_of_the_stagger`, `test_inset_rates_where_several_plies_stop_together`) |
| Pieces of a split cap (equations: exact lists and refusals, the edge rate by hand) | exact; `pytest.approx` default (`test_a_region_named_in_on_takes_in_its_pieces`, `test_a_moving_edge_on_a_piece_is_judged_by_the_width_of_the_cap`) |
| Rounding, refusals, names | `pytest.approx` default or exact (`tests/test_design.py`) |
| Rounding on made-up designs | half a ply (`tests/test_rounding_conserves.py`) |
| Section stiffness (skips without the section model) | $10^{-3}$ relative (`tests/test_consumers.py`) |
