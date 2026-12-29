# R · Reference theory

The R manual derives what plybook computes. Each R document states the problem, the
definitions and assumptions, the derivation equation by equation, the algorithm, the
function that implements it, its limits, the V document that checks it and its
references. Equations are numbered by document, (R1.2), and symbols are listed in
[R0](R0_notation.md).

plybook computes no stiffness. The ply and laminate theory it hands its results to
(the reduced stiffness $\bar{\mathbf Q}$, the ABD matrices, the through-thickness
theories and failure) is derived in the
[constitutive model's R manual](https://samhughes-fea.github.io/laminate-constitutive-model/r/index.html)
and is not repeated here. Where a ply lies on the blade, in metres, is the geometry
kernel's.

## Documents

| Key | Title | Implemented in | Checked in |
|---|---|---|---|
| [R0](R0_notation.md) | Notation, abbreviations and bibliography | – | – |
| [R1](R1_binding.md) | From layer keys to a laminate | `PlyDefinition`, `PlyBook.laminate` | [V1](../v/V1_binding.md) |
| [R2](R2_ply_count_and_mass.md) | Ply count, areal mass and the ply table | `PlyBook.ply_count`, `PlyBook.mass_per_area`, `ply_table` | [V2](../v/V2_ply_count_and_mass.md) |
| [R3](R3_windio_book.md) | A ply book from a windIO table | `material_card`, `book_from_windio` | [V3](../v/V3_windio_book.md) |
| [R4](R4_ply_groups_and_drop_rules.md) | Ply groups, drop schedules and the stagger | `PlyGroup`, `PlyStack`, `drop_stations`, `DropRule`, `Stagger`, `stagger_report`, `span_drop_report` | [V4](../v/V4_ply_groups_and_drop_rules.md) |
| [R5](R5_whole_plies.md) | windIO layer thickness as whole plies | `whole_ply_extents`, `WholePlies`, `WholePlyRow`, `SplitLayerRow` | [V5](../v/V5_whole_plies.md) |
| [R6](R6_design_variable_map.md) | The design-variable map | `DesignVariable`, `DesignMap`, `Stagger.inset_rate`, `round_to_whole_plies` | [V6](../v/V6_design_variable_map.md) |

```{toctree}
:maxdepth: 1
:caption: R documents

R0_notation
R1_binding
R2_ply_count_and_mass
R3_windio_book
R4_ply_groups_and_drop_rules
R5_whole_plies
R6_design_variable_map
```
