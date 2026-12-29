# V3 · A ply book from a windIO table

## Scope

Checks [R3](../r/R3_windio_book.md): the elastic mapping (R3.1)–(R3.2), the
strength rule, the fibre angle (R3.3), its sign (R3.4), (R3.5) and the book's names, cards and flags.

## Method

windIO entries in the schema's shapes are read and compared with the expected card field by
field. The orthotropic one is made up, with a different value for each index that has to be kept
apart. The triax, foam, resin and gelcoat are rounded from the public windIO file of the IEA 15 MW
reference turbine {cite:p}`gaertner2020`. A layer table
with skin, cap, web and coating layers is read into a book and bound to a laminate.

## Results

| Check | Result |
|---|---|
| Orthotropic moduli, shear moduli and Poisson ratios in windIO order | exact, entry for entry |
| Isotropic $G$ from (R3.2) when not given; the file's $G$ when given | to rounding; exact |
| Strengths with $S$ missing, all zero, or none | no strengths on the card |
| One shear strength for an orthotropic material | the same strength in all three planes |
| A material with no `orth` field | read as isotropic |
| Strengths all published | the nine strengths, entry for entry |
| A material with no modulus, two moduli for an orthotropic one, no $\nu$ | refused, naming the material and the missing key |
| An isotropic material with different values in a list; an orthotropic one with four values | refused, naming the material and the constant |
| One ply per layer, named as the layer; one card per material; `ply_t` | as given |
| Angle varying along the span, without and with $s(z)$ | refused; (R3.3) at two spans |
| A layer at $10°$ on both caps of a kernel blade: the fibre's part towards the leading edge, with and without whole plies (R3.4) | $\sin 10°$ on every element of both caps, to $10^{-12}$ |
| A layer at $30°$ on both webs: the fibre's part towards the pressure side (R3.5) | $\sin 30°$ to 0.05, for the taper of the webs; the wrong sense is off by 1 |
| Layers at $0°$ or $90°$, an isotropic one, one on a web; an off-axis one on neither side | one ply, as in the file; refused |
| Cards passed in, an unknown material, a duplicate layer | used; refused; refused |

## Against pyNuMAD

Kind of evidence: code to code. Sandia's pyNuMAD reads the same windIO 1.x tables in code that shares nothing with
plybook. An opt-in test reads public blade files with both. It was run on the six example files that come with pyNuMAD
1.0.0, and all agree.

| Check | Tolerance, and why |
|---|---|
| Moduli, shear moduli, Poisson ratios and density of every material a layer uses | none: both copy the file's numbers |
| Ply thickness | $10^{-12}$ relative, for pyNuMAD's change to millimetres |
| Each layer's material, and its angle where that is constant | exact; $10^{-12}$ degrees, for pyNuMAD's mean |

The files have no layer off $0°$ and $90°$, so this does not check the sign of an angle; the kernel mesh check above does.
Where a file gives no ply thickness pyNuMAD assumes 1 mm and plybook none, so those are not compared. The ply counts are in [V5](V5_whole_plies.md).

## Limits

CI reads no published blade. The opt-in test `tests/test_windio_reference_blades.py`
(marker `private_data`) reads the open blades of a blade database checkout and checks
behaviour only: every material becomes a card or is refused by name, and every layer
gets a ply under its name. It commits and asserts no values from those files
([decision 0003](../decisions/0003-public-blade-checks-opt-in.md)); comparing the stacks
with the orchestrator's is the orchestrator's global check.

## In CI

The fibre's direction is of the equations: the reference is the schema's definition, and the tolerance of $10^{-12}$ is for
round-off (`test_a_positive_windio_angle_turns_the_fibre_towards_the_leading_edge_on_both_sides`). The others are exact or
`pytest.approx` default. All are in `tests/test_windio.py`.
Not in CI: `tests/test_code_to_code_windio.py`, which needs pyNuMAD and a public blade file; its docstring says how to run it.
