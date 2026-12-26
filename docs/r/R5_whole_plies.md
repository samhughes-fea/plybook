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
4. Inside a layer the plies that drop first lie innermost, as in a `PlyGroup`
   ([R4](R4_ply_groups_and_drop_rules.md)).

## 3. Derivation

**Count.** The ply count at span $z$ is the nearest whole number (R5.1):

$$
n(z) = \left\lfloor \frac{T(z)}{t_p} + \tfrac12 \right\rfloor .
\tag{R5.1}
$$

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
the wall by (R4.4) to (R4.6), each ramped end of the kernel's band becoming an `Inset`
from that end.

## 4. Algorithm

`whole_ply_extents(extents, book, rule=, geo=, zs=)`: for each extent, read $t_p$; keep
the extent when there is none. Otherwise sample $T$ (R5.1 to R5.3), refine the grid with
every crossing, and emit one `LayerExtent` per interval of each $W_k$. Each carries the
key `"<layer>#<k>"`, thickness $t_p$, the band's arc window (or its stagger) and the
position above. Report one `WholePlyRow` per layer: $t_p$, $K$, the largest
$|n t_p - T|$ on the refined grid, $r$, and whether the layer vanishes somewhere
($0 < T < t_p / 2$).

With `per_ply=False` the layer keeps its own key and one extent per span run where
$n(z) \ge 1$, whose thickness is the step law $n(z)\,t_p$. The law is a kernel `TableLaw`
with two knots one floating-point step apart at each crossing, so it is never between two
counts; at the crossing itself it gives the count before it. Only the ends of the runs are
drop stations. The plies, and so the report, are the same: use it when a stack has more
plies than the mesh or the solver's cards should carry one by one.

## 5. Limits

- A ply's span window is decided by the count alone. Span spacing of the drops is
  checked by `span_drop_report` (R4), not enforced.
- The arc window does not change with the count. A layer whose file arc window tapers
  keeps that taper on every ply.
