# V · Validation

The V manual is the evidence that plybook computes what the [R manual](../r/index.md)
derives. Each V document evaluates the code against a closed form or an independent
computation, states the error measured, and names the test that keeps the check in CI.
Each R document links to the V document that checks it, and each V document links back.

## Documents

| Key | Title | Checks | R | Tests |
|---|---|---|---|---|
| [V1](V1_binding.md) | Binding layer keys to a laminate | Order, angle law, filtering, errors; the coupling sign of an unsymmetric stack; the $\pm\theta$ coupling | [R1](../r/R1_binding.md) | `tests/test_book.py` |
| [V2](V2_ply_count_and_mass.md) | Ply count and areal mass | Whole and non-whole counts, the tolerance, the areal mass with and without mass-only plies | [R2](../r/R2_ply_count_and_mass.md) | `tests/test_book.py` |
| [V3](V3_windio_book.md) | A ply book from a windIO table | Elastic mapping, strength rule, fibre angle, names and errors | [R3](../r/R3_windio_book.md) | `tests/test_windio.py` |

The stiffness that plybook's laminates produce is validated in the
[constitutive model's V manual](https://samhughes-fea.github.io/laminate-constitutive-model/v/index.html);
the checks here use its ABD only to show that plybook built the stack it was asked for.

```{toctree}
:maxdepth: 1
:caption: V documents

V1_binding
V2_ply_count_and_mass
V3_windio_book
```
