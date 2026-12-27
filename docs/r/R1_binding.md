# R1 · From layer keys to a laminate

## 1. Problem

The geometry kernel reports, for each shell element or section wall, an ordered list
of layer keys and the thickness of each layer. Turn that list into the
laminate-constitutive-model `Laminate` that a solver or section tool uses: which
material each ply is made of, its fibre angle, its thickness and its place in the
stack, with the laminate's axes tied to the kernel's element frame.

## 2. Definitions and assumptions

1. A **ply definition** is a name $\kappa$, a material card $\mathcal M$, a fibre angle
   $\theta$ (a constant or a function of span $s$), a structural flag and an optional
   nominal ply thickness $t_\mathrm{p}$ ([R2](R2_ply_count_and_mass.md)).
2. A **ply book** maps each name to one definition; names are unique.
3. The kernel lists an element's $n$ layers **inside first**, $(\kappa_k, t_k)$ for
   $k = 1, \dots, n$, and its element normal $\mathbf e_3$ points out of the section
   on the skin.
4. The angle of a layer is taken at one span position $s$ per element, the element's
   owning station. The angle does not vary within an element.
5. A non-structural ply (a bond line, a coating) adds mass and no stiffness. A core is
   structural.
6. A material card holds a stiffness $\mathbf C$ in material axes, given by orthotropic
   constants or as a general $6 \times 6$ matrix, and its expansion $\boldsymbol\alpha$,
   $\boldsymbol\beta$. Both are monoclinic about $\mathbf e_3$, (R1.8).

## 3. Derivation

A `Laminate` lists its plies bottom to top along its own $+z$ axis, and its
$z$ coordinates run from the reference surface ([constitutive model R3](https://samhughes-fea.github.io/laminate-constitutive-model/r/index.html)).
Place the laminate's $+z$ on the element normal and its $x$ axis on $\mathbf e_1$:

\begin{equation*}
\hat{\mathbf x} = \mathbf e_1, \qquad \hat{\mathbf z} = \mathbf e_3 .
\tag{R1.1}
\end{equation*}

With (R1.1) "inside first" is "bottom first", so layer $k$ of the kernel is ply $k$ of
the laminate and no reordering is needed. The fibre angle of ply $k$ is its
definition's angle at the element's span position,

\begin{equation*}
\theta_k = \theta_{\kappa_k}(s),
\tag{R1.2}
\end{equation*}

measured counter-clockwise about $\hat{\mathbf z}$ from $\hat{\mathbf x}$, which by (R1.1)
is counter-clockwise about $\mathbf e_3$ from $\mathbf e_1$: the convention of the
constitutive model, so the angle passes through unchanged.

**Angles from a fibre rule.** A ply may carry a rule the geometry kernel evaluates on the
surface instead (a fixed direction, or a geodesic). The kernel then reports an angle
$\vartheta_k$ in radians for each layer, about the same normal and from the same
$\mathbf e_1$, and no number (NaN) for a layer without a rule. Where these angles are
passed, (R1.2) becomes

\begin{equation*}
\theta_k = \begin{cases}
\dfrac{180}{\pi}\, \vartheta_k & \text{where the kernel reports one,} \\[1ex]
\theta_{\kappa_k}(s) & \text{otherwise.}
\end{cases}
\tag{R1.10}
\end{equation*}

Only the unit changes, because both angles are measured in the same frame. So a rule whose
angle is the same everywhere must give the laminate, and the section, of a book ply with
that constant angle. Ply $k$ is then

\begin{equation*}
P_k = \bigl(\mathcal M_{\kappa_k},\; t_k,\; \theta_k\bigr),
\tag{R1.3}
\end{equation*}

with its thickness taken from the kernel, not from the book, because the kernel's
thickness is the one the geometry was built with. The laminate thickness is the sum of
the plies kept,

\begin{equation*}
h = \sum_{k \in \mathcal K} t_k ,
\tag{R1.4}
\end{equation*}

where $\mathcal K$ is every layer, or only the structural layers when non-structural
plies are left out. The constitutive model then places the plies from the bottom,
the top of ply $k$ at

\begin{equation*}
z_k = e - \tfrac12 h + \sum_{j \le k,\, j \in \mathcal K} t_j ,
\tag{R1.5}
\end{equation*}

with $e$ the offset plybook passes through, and integrates the stiffness by CLT
{cite:p}`jones1999`,

\begin{equation*}
(\mathbf A, \mathbf B, \mathbf D) = \sum_{k \in \mathcal K} \bar{\mathbf Q}_k
\Bigl(z_k - z_{k-1},\; \tfrac12 (z_k^2 - z_{k-1}^2),\; \tfrac13 (z_k^3 - z_{k-1}^3)\Bigr).
\tag{R1.6}
\end{equation*}

(R1.5) and (R1.6) are the constitutive model's; they are written here only to show
two consequences of the binding that the V manual checks. First, because the order
is preserved, an unsymmetric stack gives a coupling matrix whose sign shows which
face is which: for two equal plies, $0°$ inside and $90°$ outside, $e = 0$,

\begin{equation*}
B_{11} = \tfrac12 t^2 \bigl(\bar Q_{11}(90°) - \bar Q_{11}(0°)\bigr) = \tfrac12 t^2 (Q_{22} - Q_{11}) < 0 .
\tag{R1.7}
\end{equation*}

Reversing the order would change its sign. Second, because the angle is measured
about $\mathbf e_3$, a $+\theta$ and a $-\theta$ ply of the same material and thickness
have $A_{16}$ of opposite sign, and a balanced pair has $A_{16} = 0$.

**General materials.** (R1.3) hands over the whole card, so nothing in the binding depends
on how the stiffness is given, and the expansion travels with it. The card must be
monoclinic about $\mathbf e_3$: in Voigt order $[11, 22, 33, 23, 13, 12]$,

\begin{equation*}
C_{ij} = 0, \quad \alpha_j = \beta_j = 0 \qquad (i \in \{1, 2, 3, 6\},\; j \in \{4, 5\}) .
\tag{R1.8}
\end{equation*}

This is what the constitutive model needs of a ply to split $\mathbf C$ into in-plane and
transverse shear parts; a turn about $\mathbf e_3$ keeps it, so it can be checked once on the card,
whatever the ply's angle. The binding has a consequence to check: let
$\mathbf C(\phi)$, $\boldsymbol\alpha(\phi)$ be an orthotropic material written in axes
turned by $-\phi$ about $\mathbf e_3$, that is, its properties at a ply angle $\phi$. Turns
about one axis add, so

\begin{equation*}
P\bigl(\mathbf C(\phi), \boldsymbol\alpha(\phi);\; t,\; \theta\bigr) \equiv
P\bigl(\mathbf C(0), \boldsymbol\alpha(0);\; t,\; \theta + \phi\bigr) ,
\tag{R1.9}
\end{equation*}

and the two plies give the same $\mathbf A, \mathbf B, \mathbf D$ and the same thermal
force and moment.

## 4. Algorithm

| Step | Operation |
|---|---|
| Define | a card that breaks (R1.8) raises when the ply is defined, naming the ply |
| Check | equal numbers of keys and thicknesses; every thickness positive and finite |
| Look up | $\kappa_k \to$ definition; an unknown key raises and names the book's plies |
| Angle | (R1.10) with the kernel's angles, one per key, else (R1.2) at $s$; an infinite angle, or a book angle that is not finite, raises |
| Filter | with `structural_only`, drop non-structural plies; no ply left raises |
| Build | (R1.3) for each ply kept, then `Laminate(plies, offset=e)` |

## 5. Implementation

{py:class}`~plybook.PlyDefinition` holds a definition and evaluates (R1.2) in
{py:meth}`~plybook.PlyDefinition.angle_at`; {py:class}`~plybook.PlyBook` holds the
definitions and builds the laminate in {py:meth}`~plybook.PlyBook.laminate`, which takes
the kernel's angles of (R1.10) as `angles=`;
{py:func}`~plybook.book_from_materials` makes a book with one ply per material card.

## 6. Limits

- A material that breaks (R1.8), a triclinic one or an orthotropic one tilted out of the
  ply plane, cannot be a ply
  ([decision 0004](../decisions/0004-generalised-section-model.md), choice 5).
- The angle is constant within an element: (R1.2) is evaluated once, at $s$. A fibre
  angle that varies fast along the span needs elements short enough for that.
- With `structural_only`, a non-structural ply is removed and the stack closes up:
  (R1.4) and (R1.5) no longer count its thickness, so the plies above it sit lower and
  $\mathbf D$ is that of the thinner stack. A bond line thin against the laminate makes
  little difference; a thick non-structural layer should be kept, as a structural ply
  with a negligible stiffness, if its lever arm matters.
- plybook checks the thicknesses it is given but not that they agree with a nominal
  ply thickness; [R2](R2_ply_count_and_mass.md) does that on request.

## 7. Verification

Order, angle law, filtering, errors and the two consequences (R1.7) and the
$\pm\theta$ coupling, general materials, (R1.8) and (R1.9), and the kernel's angles,
(R1.10): [V1](../v/V1_binding.md).

## 8. References

The ABD integral (R1.6) is classical laminate theory, {cite:t}`jones1999`, chapter 4;
its implementation and derivation are the constitutive model's.
