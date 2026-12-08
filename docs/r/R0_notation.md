# R0 · Notation, abbreviations and bibliography

This document fixes the symbols, units and conventions used by every R document,
expands the abbreviations of all four manuals, and holds the bibliography. A symbol
defined here keeps its meaning everywhere; a document that needs a new symbol adds it
here in the same change.

## Conventions

1. **Units.** SI throughout: metres, kilograms, seconds. Fibre angles are given in
   degrees to every public function.
2. **Frames.** The kernel's E frame at an element: $\mathbf e_1$ in the element's
   plane, $\mathbf e_3$ the outward element normal. A laminate's $x$ axis is
   $\mathbf e_1$ and its $+z$ axis is $\mathbf e_3$ ([R1](R1_binding.md)).
3. **Order.** Layers are numbered $k = 1, \dots, n$ in the kernel's order, inside
   first; the same index numbers the laminate's plies from the bottom.
4. **Equations and figures** are numbered within their document and carry its key:
   (R1.3), Figure R1.1.
5. **Citations** are author and year, for example {cite:t}`jones1999`; the entries are
   listed at the end of this document.

## Symbols

| Symbol | Meaning | Unit | Defined in |
|---|---|---|---|
| $\kappa_k$ | Layer key of layer $k$, the name of a ply definition | – | [R1](R1_binding.md) |
| $t_k$ | Thickness of layer $k$ as the kernel reports it | m | R1 |
| $n$ | Number of layers in an element or wall | – | R1 |
| $s$ | Span position at which fibre angles are evaluated (the element's owning station) | m | R1 |
| $\theta_k(s)$ | Fibre angle of layer $k$, counter-clockwise about $\mathbf e_3$ from $\mathbf e_1$ | deg | (R1.2) |
| $\mathcal M_k$ | Material card of layer $k$ | – | R1 |
| $h$ | Laminate thickness | m | (R1.4) |
| $z_k$ | Height of the top of ply $k$ above the reference surface | m | (R1.5) |
| $e$ | Laminate offset: height of its mid-plane above the reference surface | m | (R1.5) |
| $\bar{\mathbf Q}_k$ | Reduced stiffness of ply $k$ in laminate axes | Pa | constitutive model |
| $\mathbf A, \mathbf B, \mathbf D$ | Membrane, coupling and bending stiffness of a laminate | N/m, N, N·m | (R1.6) |
| $t_\mathrm{p}$ | Nominal cured thickness of one ply | m | [R2](R2_ply_count_and_mass.md) |
| $\nu$ | Number of plies a layer holds, before rounding | – | (R2.1) |
| $N$ | Number of plies a layer holds, rounded | – | (R2.2) |
| $\epsilon_\mathrm{r}$ | Relative tolerance on the ply count | – | (R2.3) |
| $\rho_k$ | Density of the material of layer $k$ | kg/m³ | R2 |
| $m_A$ | Areal mass of a stack | kg/m² | (R2.4) |

## Abbreviations

| Abbreviation | Meaning |
|---|---|
| ABD | The membrane ($\mathbf A$), coupling ($\mathbf B$) and bending ($\mathbf D$) stiffness matrices of a laminate |
| CLT | Classical laminate theory |
| E frame | The geometry kernel's element frame ($\mathbf e_1$, $\mathbf e_2$, $\mathbf e_3$) |
| U, R, V, D | The use, reference, validation and development manuals |
| windIO | The wind-energy ontology whose `layers` table describes a blade's composite layup |

## Bibliography

```{bibliography}
:all:
```
