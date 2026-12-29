# R3 · A ply book from a windIO table

## 1. Problem

A windIO 2.x blade lists its `materials` and, under the blade's structure, its
`layers`. Each layer names a material, a thickness along the span and a fibre
orientation. The geometry kernel places the geometric half of each layer and keys it
by the layer's name (`blade.layer_extents_from_windio`). Build the other half, the ply
book, under the same names, so the kernel's layer keys bind to it with
[R1](R1_binding.md).

## 2. Definitions and assumptions

1. The caller hands in the loaded `materials` and `layers` lists. plybook reads no
   file and no database ([decision 0001](../decisions/0001-ply-book-not-band-shapes.md)).
2. One ply definition per layer, named as the layer. Layers that share a material
   share one material card.
3. An orthotropic material (`orth` true) gives three moduli, three shear moduli and
   three Poisson ratios in windIO's order:
   $E = [E_1, E_2, E_3]$, $G = [G_{12}, G_{13}, G_{23}]$,
   $\nu = [\nu_{12}, \nu_{13}, \nu_{23}]$. An isotropic one gives scalars $E$, $\nu$
   and optionally $G$; a list is taken where its values are all equal. Any other number of values,
   or an isotropic material with different ones, is a fault in the file and is refused.
4. windIO fibre orientations are in degrees, on a grid of normalised span
   $s \in [0, 1]$, about $\mathbf e_1$ of the kernel's E frame.
5. Published values only. A value the file does not give is not filled in.

## 3. Derivation

**Elastic constants.** For an orthotropic material the card's constants are the
file's, entry for entry (R3.1):

$$
(E_1, E_2, E_3, \nu_{12}, \nu_{23}, \nu_{13}, G_{12}, G_{23}, G_{13})
\;\leftarrow\; (E[0], E[1], E[2], \nu[0], \nu[2], \nu[1], G[0], G[2], G[1]).
\tag{R3.1}
$$

For an isotropic material with $G$ given, every modulus is $E$, every ratio $\nu$
and every shear modulus $G$. Without $G$, the isotropic relation (R3.2) closes the
set; it is the definition of isotropy, not an estimate:

$$
G = \frac{E}{2(1 + \nu)}.
\tag{R3.2}
$$

**Strengths.** The card carries strengths only when the five in-plane ones,
$X_t, X_c, Y_t, Y_c, S_{12}$, are all published and positive: `Xt[0:2]`, `Xc[0:2]`
and `S[0]` for an orthotropic material, the scalars for an isotropic one (with
$Y = X$). The through-thickness ones are taken when published. Otherwise the card has
no strengths (`MaterialCard.strength is None`): a zero or a missing value in a
public blade file means "not published", and a stiffness or mass analysis needs
none. A failure analysis of such a ply raises.

**Fibre angle.** A layer whose orientation is the same at every grid point gets that
constant angle. Otherwise the angle at span $z$ is the linear interpolation of the
grid at $s(z)$ (R3.3), with $s(z)$ the caller's map from span to the windIO grid:

$$
\theta(z) = \operatorname{interp}\bigl(s(z);\; s_i, \theta_i\bigr).
\tag{R3.3}
$$

**Ply thickness.** A material's `ply_t`, when given and positive, is the nominal ply
thickness of every layer made of it ([R2](R2_ply_count_and_mass.md)).

## 4. Algorithm

`book_from_windio(materials, layers, s_of_z=..., cards=..., non_structural=...)`:
for each layer, take its material's card (from `cards` if given, else
`material_card`, made once per material), its angle (R3.3) and its material's
`ply_t`, and add a ply named as the layer. `non_structural` names materials or
layers that add mass and no stiffness, by the design basis in use.

## 5. Limits

- A material with no modulus (mass only) cannot become a card; its card is passed in
  `cards`.
- An isotropic material must give $\nu$; none is assumed.
- windIO turns a positive angle towards the leading edge on either surface. Assumption 4 takes it about the outward
  normal, which turns it towards the trailing edge on the suction side: the sign of an off-axis layer is wrong there
  (bug [PB-010](../d/D6_bug_log.md#pb-010)). `book_from_windio` names such layers in a warning. Layers at 0° or 90° and
  isotropic materials are not affected.
- The angle is one value per element ([R1](R1_binding.md), assumption 4).

## 6. Checked in

[V3](../v/V3_windio_book.md); `tests/test_windio.py`.
