# V3 · A ply book from a windIO table

## Scope

Checks [R3](../r/R3_windio_book.md): the elastic mapping (R3.1)–(R3.2), the
strength rule, the fibre angle (R3.3) and the book's names, cards and flags.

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
| Cards passed in, an unknown material, a duplicate layer | used; refused; refused |

## Limits

CI reads no published blade. The opt-in test `tests/test_windio_reference_blades.py`
(marker `private_data`) reads the open blades of a blade database checkout and checks
behaviour only: every material becomes a card or is refused by name, and every layer
gets a ply under its name. It commits and asserts no values from those files
([decision 0003](../decisions/0003-public-blade-checks-opt-in.md)); comparing the stacks
with the orchestrator's is the orchestrator's global check.

## In CI

All exact or `pytest.approx` default, in `tests/test_windio.py`.
