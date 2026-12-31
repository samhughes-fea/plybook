# R5 · windIO layer thickness as whole plies

## 1. Problem

The geometry kernel places each layer of a windIO table as layer extents
(`blade.layer_extents_from_windio`). Each extent has a band on a host, a span window, a stack
position, the layer's key and the file's thickness $T(z)$, a continuous law of span.
[Decision 0005](../decisions/0005-ply-book-sets-thickness.md) says every thickness the
kernel places comes from the ply book. Turn each extent into whole plies of its book
ply, and report how far they are from the file.

## 2. Definitions and assumptions

1. $t_p$ is the book ply's `ply_thickness` (windIO `ply_t`). A layer whose ply has none
   (a core, a bond line) keeps $T(z)$ and is reported as continuous.
2. $T(z)$ is piecewise linear in $z$. A kernel `TableLaw` is, between its knots. Any
   other law is sampled (`zs`, or 65 even samples) and read as linear between samples.
3. A thickness that varies across the band (`ThicknessField`) is refused. A windIO layer
   has none.
4. Layers *of one ply* have the same material card, $t_p$, fibre angle and role (structural or
   mass only), so their plies are interchangeable. A *wall* is one host of the kernel: a web or
   a part of the skin. A layer *covers* a band on it where it falls short of either edge by at most
   1 % of the wall's width and at most a tenth of the band's own width, so a layer beside a sliver does
   not cover it. Two bands are the same where each covers the other.
5. Inside a layer the plies that drop first lie innermost, as in a `PlyGroup`
   ([R4](R4_ply_groups_and_drop_rules.md)).

## 3. Derivation

**Count.** The ply count at span $z$ is the nearest whole number (R5.1):

$$
n(z) = \left\lfloor \frac{T(z)}{t_p} + \tfrac12 \right\rfloor .
\tag{R5.1}
$$

A half rounds up. A count within $10^{-9}$ ply below a half is taken as the half, because the quotient of two decimal
thicknesses is not exact: 0.15 mm over 0.1 mm comes out just below 1.5.

**Windows.** Ply $k \ge 1$ lies where $n(z) \ge k$, that is where
$T(z) \ge (k - \tfrac12)\,t_p$ (R5.2). On a piecewise linear $T$ the ends of that set
are the crossings of the level, found exactly on each linear piece (R5.3):

$$
W_k = \{ z : T(z) \ge (k - \tfrac12)\,t_p \},
\tag{R5.2}
$$

$$
z^* = z_i + \frac{(k - \tfrac12)\,t_p - T_i}{T_{i+1} - T_i}\,(z_{i+1} - z_i).
\tag{R5.3}
$$

A $W_k$ of several intervals (a layer that thins and regrows) gives one extent per
interval. Each end inside the blade is a drop station of the kernel's mesh.

**Error.** Rounding to the nearest whole number gives the bound (R5.4) at every $z$. It
is reached at each crossing:

$$
\bigl| n(z)\,t_p - T(z) \bigr| \le \tfrac12\,t_p .
\tag{R5.4}
$$

**Split layers.** A table may split one material into two layers of a wall, such as the two
faces of a web or the outer and inner skin. Rounded one by one by (R5.1), $m$ such layers leave the
wall up to $\tfrac12 m\,t_p$ from the file. They share their rounding instead. Let layers
$j = 1, \dots, m$ of one ply, the outermost first, lie on the same band at $z$, with
$c_j = T_j / t_p$, and let $A$ be the layers of that ply on wider bands over it. The band's plies are what
the rounded total leaves after the plies of $A$,

$$
M(z) = \left\lfloor \sum_{a \in A} c_a + \sum_{j=1}^{m} c_j + \tfrac12 \right\rfloor - \sum_{a \in A} n_a ,
\tag{R5.6}
$$

and are shared as

$$
n_j = \lfloor c_j \rfloor + g_j , \qquad \sum_{j=1}^{m} g_j = M - \sum_{j=1}^{m} \lfloor c_j \rfloor , \qquad g_j \in \{0, 1\} ,
\tag{R5.7}
$$

where $g_j = 1$ for the largest remainders $c_j - \lfloor c_j \rfloor$, and of equal ones the outermost.
Under wider layers that overlap without covering each other, $M$ can lie outside the reach of (R5.7). The largest
remainders then take a second ply, or the smallest give one up, the innermost first, until the band has its $M$.
The widest band is counted first, so a layer that also lies where the other does not keeps (R5.1) and
the wall is right on both sides of the narrower one's edge. The total is within
$\tfrac12 t_p$ of the file, as in (R5.4), and each layer within $t_p$.

Of two equal faces, the outer one has one ply more wherever the total is odd. As the faces taper they
then lose plies in turn, and no ply stops where another starts. Rounding the running total from the
outer face gives the same total but not this: the outer face then loses its ply at $c = k + \tfrac12$, where the total
does not change, so the inner one gains a ply there and loses it again.

The counts change only where the total crosses a half, or a $c_j$ or a difference
$c_i - c_j$ crosses a whole number. All are found exactly, as in (R5.3).

**Material.** The report's thickness ratio is the span integral of the whole-ply
thickness over the file's, summed over the layer's hosts (R5.5). It is 1 where $T$ is a
whole number of plies throughout; elsewhere it is reported, not corrected:

$$
r = \frac{\sum_k t_p\,|W_k|}{\int T(z)\,dz}.
\tag{R5.5}
$$

**Stack position.** For a layer at kernel position $p$ with at most $K$ plies, ply $k$
takes position $p + \tfrac12 (K - k)/K$. That is inside the layer's place, shortest ply
innermost and ply 1 outermost.

**Stagger.** With a `DropRule`, the layer's plies (inside first) are staggered across
the wall by (R4.4) to (R4.12), tightened to the width of the layer's band and sampled as there, each ramped end of the kernel's band becoming an `Inset`
from that end.

## 4. Algorithm

`whole_ply_extents(extents, book, rule=, geo=, zs=)`: for each extent, read $t_p$; keep
the extent when there is none. Otherwise sample $T$ (R5.1 to R5.3), with (R5.6) and (R5.7) where layers of one ply
share a band, refine the grid with
every crossing, and emit one `LayerExtent` per interval of each $W_k$. Each carries the
key `"<layer>#<k>"`, thickness $t_p$, the band's arc window (or its stagger) and the
position above. Report one `WholePlyRow` per layer: $t_p$, $K$, the largest
$|n t_p - T|$ on the refined grid, $r$, and whether the layer vanishes somewhere
($0 < T < t_p / 2$, or $T > 0$ with no ply where its rounding is shared). `WholePlies.splits` lists the wall,
the layers, the span and their plies wherever (R5.7) gives a layer another count than (R5.1), or
leaves one layer with no ply and another with some (`without_ply`).

With `per_ply=False` the layer keeps its own key and one extent per span run where
$n(z) \ge 1$, whose thickness is the step law $n(z)\,t_p$. The law is a kernel `TableLaw`
with two knots one floating-point step apart at each crossing, so it is never between two
counts; at the crossing itself it gives the count before it. Only the ends of the runs are
drop stations. The plies, and so the report, are the same: use it when a stack has more
plies than the mesh or the solver's cards should carry one by one.

## 5. Limits

- A ply's span window is decided by the count alone. Span spacing of the drops is
  checked by `span_drop_report` (R4), not enforced.
- Two layers of one ply whose bands overlap, neither covering the other, are rounded one by one, so the wall can be up
  to a ply off where they overlap. A narrower layer under both takes up what they leave, and can then be more than a
  ply from its own thickness; `WholePlyRow.max_difference` says how far.
- Where the total is odd the wall is not symmetric about its middle, by one ply.
- **Do not use a one-sided wall for web buckling or local bending.** A wall of two faces under
  1.5 plies in total has a ply on one face only. Its in-plane stiffness is the nearest whole plies
  can give, but its own plate bending stiffness is far below the file's: with a core, that stiffness
  comes from the two faces pulling against each other, and one face is gone. `WholePlies.splits` lists
  these spans, with the bare layer in `without_ply`, and the report says that layer vanishes.
- Where an inner layer stops short of the outer one's edge on one host and not on the next, the odd
  ply can lie in the outer layer on one host and in the inner layer on the other.
- The arc window does not change with the count. A layer whose file arc window tapers
  keeps that taper on every ply.
