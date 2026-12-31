# V2 · Ply count, areal mass and the ply table

## Scope

Checks [R2](../r/R2_ply_count_and_mass.md): the ply count (R2.1)–(R2.3), the areal
mass (R2.4) and the ply table (R2.5).

## Method

A unidirectional ply of nominal thickness $t_\mathrm{p} = 1$ mm is counted in layers
chosen on both sides of the tolerance (R2.3), and the areal mass of stacks is compared
with $\sum \rho_k t_k$ evaluated by hand from the material cards' densities.

## Results

| Check | Result |
|---|---|
| 3 mm of 1 mm plies | 3 |
| $3.1\,t_\mathrm{p}$ (within 5 % of 3) | 3 |
| $2.5\,t_\mathrm{p}$ and $3.4\,t_\mathrm{p}$ (outside 5 %) | refused, with the fractional count in the message |
| $0.97\,t_\mathrm{p}$ and $0.5\,t_\mathrm{p}$ | 1, and refused |
| $10.49\,t_\mathrm{p}$ and $20.6\,t_\mathrm{p}$ | 10 and 21: from $N = 10$ every thickness is accepted, the limit stated in R2 |
| A ply with no nominal thickness | refused |
| Areal mass of one layer against $\rho t$ | exact to rounding |
| Areal mass of a stack with a mass-only bond line | $\rho \sum t_k$ to $10^{-12}$, bond included |
| More layer keys than thicknesses, or fewer | refused, with both lengths |
| A negative, NaN or infinite thickness, in the areal mass and the ply table | refused, with the layer |

### The ply table

Kind of evidence: equations.

| Check | Tolerance, and why |
|---|---|
| Three elements of 2, 3 and 5 m², one covered in part: every row's elements, thinnest and thickest share, area, volume and mass, worked by hand | counts and thicknesses exact; the rest $10^{-12}$ relative, for round-off |
| The table's mass against (R2.4) summed over the elements | $10^{-12}$ relative, for round-off |
| Six 1 mm plies to two over a straight 6 m cap at 1:20, on the kernel's shell mesh: each ply's mass, as density times thickness times length times the width its ramp leaves | $10^{-3}$ relative: the mesh's flat elements are $4 \times 10^{-4}$ narrower than the cap's arc, as in [V4](V4_ply_groups_and_drop_rules.md) |

## Limits

The densities are those of the default material library, and the 0.94 mm ply of the test book is that of a triaxial glass
fabric in {cite:t}`resor2013`, Table 5; nothing here checks a real
blade's laminate mass against a weighed part.

## In CI

| Check | Tolerance in the test |
|---|---|
| Counts and refusals | exact (`test_ply_count_and_mass`, `test_ply_count_tolerance_is_relative_to_the_count`) |
| Areal mass | `pytest.approx` default and $10^{-12}$ relative (`test_ply_count_and_mass`, `test_leaving_out_a_mass_only_ply_closes_the_stack`) |
| The ply table | as above (`test_a_table_worked_by_hand`, `test_the_mass_of_a_staggered_cap_worked_by_hand`, `test_bad_tables_are_refused`) |
| Lists of different lengths | the error type and message (`test_areal_mass_refuses_lists_of_different_lengths`) |
| Bad thicknesses | the error type and message (`test_areal_mass_refuses_a_negative_or_non_finite_thickness`, `test_bad_tables_are_refused`) |

The ply table's are in `tests/test_report.py`, the others in `tests/test_book.py`.
