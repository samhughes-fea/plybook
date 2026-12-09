# V3 · A ply book from a windIO table

## Scope

Checks [R3](../r/R3_windio_book.md): the elastic mapping (R3.1)–(R3.2), the
strength rule, the fibre angle (R3.3) and the book's names, cards and flags.

## Method

Synthetic windIO entries in the schema's shapes, with values chosen so every index is
distinct, are read and compared with the expected card field by field. A layer table
with skin, cap, web and coating layers is read into a book and bound to a laminate.

## Results

| Check | Result |
|---|---|
| Orthotropic moduli, shear moduli and Poisson ratios in windIO order | exact, entry for entry |
| Isotropic $G$ from (R3.2) when not given; the file's $G$ when given | to rounding; exact |
| Strengths with $S$ missing, all zero, or none | no strengths on the card |
| Strengths all published | the nine strengths, entry for entry |
| A material with no modulus, two moduli for an orthotropic one, no $\nu$ | refused, naming the material |
| One ply per layer, named as the layer; one card per material; `ply_t` | as given |
| Angle varying along the span, without and with $s(z)$ | refused; (R3.3) at two spans |
| Cards passed in, an unknown material, a duplicate layer | used; refused; refused |

## Limits

No published blade is read here: the golden stacks of two public blades are the
second half of plan step P4 ([decision 0002](../decisions/0002-golden-stacks-as-committed-fixtures.md)).

## In CI

All exact or `pytest.approx` default, in `tests/test_windio.py`.
