# V · Validation

The V manual is the evidence that plybook computes what the [R manual](../r/index.md)
derives. Each V document evaluates the code against a closed form or an independent
computation, states the error measured, and names the test that keeps the check in CI.
Each R document links to the V document that checks it, and each V document links back.

## Documents

| Key | Title | Checks | R | Tests |
|---|---|---|---|---|
| [V1](V1_binding.md) | Binding layer keys to a laminate | Order, angle law, filtering, errors; the coupling sign of an unsymmetric stack; the $\pm\theta$ coupling; the kernel's angles of a fibre rule up to the section stiffness | [R1](../r/R1_binding.md) | `tests/test_book.py`, `tests/test_groups.py`, `tests/test_consumers.py` |
| [V2](V2_ply_count_and_mass.md) | Ply count, areal mass and the ply table | Whole and non-whole counts, the tolerance, the areal mass with and without mass-only plies; the ply table and a staggered cap's mass by hand | [R2](../r/R2_ply_count_and_mass.md) | `tests/test_book.py`, `tests/test_report.py` |
| [V3](V3_windio_book.md) | A ply book from a windIO table | Elastic mapping, strength rule, fibre angle, names and errors; every material and layer against pyNuMAD (opt-in) | [R3](../r/R3_windio_book.md) | `tests/test_windio.py`, `tests/test_code_to_code_windio.py` |
| [V4](V4_ply_groups_and_drop_rules.md) | Ply groups, drop schedules and the stagger | Schedule, keys and stations; the stagger against the orchestrator's to $10^{-12}$; tightening, plies per step, the widest face, span drops; whole schedules worked by hand; the kernel's mesh, ply volume and drop keys | [R4](../r/R4_ply_groups_and_drop_rules.md) | `tests/test_groups.py`, `tests/test_drops.py`, `tests/test_drop_schedule.py`, `tests/test_drop_keys.py` |
| [V5](V5_whole_plies.md) | windIO layer thickness as whole plies | Counts and ply ends at the half-ply crossings; the half-ply bound; thickness ratio; continuous, vanishing and regrowing layers; the design's total kept on made-up walls; the kernel's drop stations and mesh; a published ply schedule and pyNuMAD's counts (opt-in) | [R5](../r/R5_whole_plies.md) | `tests/test_whole_plies.py`, `tests/test_rounding_conserves.py`, `tests/test_published_schedule.py`, `tests/test_code_to_code_windio.py` |
| [V6](V6_design_variable_map.md) | The design-variable map | Layer, station and edge rates against differences of the kernel's cut report, of a span integral and of the stagger; the section model's ply derivatives chained onto the map; rounding | [R6](../r/R6_design_variable_map.md) | `tests/test_design.py`, `tests/test_rounding_conserves.py`, `tests/test_consumers.py` |

The stiffness that plybook's laminates produce is validated in the
[constitutive model's V manual](https://samhughes-fea.github.io/laminate-constitutive-model/v/index.html);
the checks here use its ABD only to show that plybook built the stack it was asked for.

```{toctree}
:maxdepth: 1
:caption: V documents

V1_binding
V2_ply_count_and_mass
V3_windio_book
V4_ply_groups_and_drop_rules
V5_whole_plies
V6_design_variable_map
```
