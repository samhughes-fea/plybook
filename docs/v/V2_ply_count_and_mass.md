# V2 · Ply count and areal mass

## Scope

Checks [R2](../r/R2_ply_count_and_mass.md): the ply count (R2.1)–(R2.3) and the areal
mass (R2.4).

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

## Limits

The densities are those of the default material library, and the 0.94 mm ply of the test book is that of a triaxial glass
fabric in {cite:t}`resor2013`, Table 5; nothing here checks a real
blade's laminate mass against a weighed part.

## In CI

| Check | Tolerance in the test |
|---|---|
| Counts and refusals | exact (`test_ply_count_and_mass`, `test_ply_count_tolerance_is_relative_to_the_count`) |
| Areal mass | `pytest.approx` default and $10^{-12}$ relative (`test_ply_count_and_mass`, `test_leaving_out_a_mass_only_ply_closes_the_stack`) |
| Lists of different lengths | the error type and message (`test_areal_mass_refuses_lists_of_different_lengths`) |

All in `tests/test_book.py`.
