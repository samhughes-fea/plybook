# R4 · Ply groups, drop schedules and the stagger

## 1. Problem

A ply group is a run of plies of one book ply that thins along the span by dropping
plies. Find each ply's span window, its layer key and the stations where plies start
or stop. A drop rule then staggers the plies across the wall so the laminate tapers at
a set slope instead of stepping. Find how far in from each ramped edge of its host
every ply stops, tightening the stagger where the host is too narrow for it, and
report where the slope steepens and where two span drops overlap their ramps. Hand
the result to the geometry kernel as layer extents. Where they lie in metres on the
blade is the kernel's ([decision 0001](../decisions/0001-ply-book-not-band-shapes.md)).

## 2. Definitions and assumptions

1. A group holds $N_0$ plies at $z_\mathrm s$, and $N_1 \le N_0$ of them run on to
   $z_\mathrm e > z_\mathrm s$. Its $d = N_0 - N_1$ drops are evenly spaced strictly
   inside the window, at the spacing that fills it (R4.1) or at one the group sets
   (`drop_spacing`), with $z_\mathrm s + d\,\Delta < z_\mathrm e$.
2. Inside a group the inner plies drop first: the outermost ply runs longest and every
   drop is on the inner face.
3. A stack is a sequence of groups in the kernel's order, inside first. Its rows are
   numbered $k = 1, \dots, n$ in that order ([R0](R0_notation.md), convention 3).
4. A drop rule has a ramp ratio $R$ (ramp length over the thickness it drops),
   $p$ plies per step, ramped edges (both, start or end; $c = 2$ or $1$ edges), the face
   that keeps the widest ply (outside or inside) and a minimum ply width
   $w_\mathrm{min}$.
5. $W(z)$ is the width in metres of the band the plies lie on: the host's width from the kernel (`host_width`), times the
   part of it that `t_range` covers. Where a web's
   foot splits a cap into pieces, it is the sum of the pieces' widths. plybook never
   measures geometry.

## 3. Derivation

### 3.1 The drop schedule along the span

The drops of a group split its window into $d + 1$ equal parts,

\begin{equation*}
\Delta = \frac{z_\mathrm e - z_\mathrm s}{d + 1} ,
\tag{R4.1}
\end{equation*}

so the $j$-th ply from the inside stops at

\begin{equation*}
z_{\mathrm e,j} =
\begin{cases}
z_\mathrm s + j \Delta , & j = 1, \dots, d , \\
z_\mathrm e , & j = d + 1, \dots, N_0 ,
\end{cases}
\tag{R4.2}
\end{equation*}

and every ply starts at $z_\mathrm s$. Each ply gets the layer key
$\kappa = \texttt{<ply>\#<m>}$, where $m$ counts the plies of that book ply in the
stack from the inside, starting at 1. The key is unique in the stack, so plies of one
material never overlap themselves on a host. The book reads the key as its ply
([R1](R1_binding.md)).

The drop stations of a stack are the set of window ends strictly inside
$(z_\mathrm{min}, z_\mathrm{max})$,

\begin{equation*}
\mathcal Z = \{\, z_{\mathrm s,k},\ z_{\mathrm e,k} \;:\; z_\mathrm{min} < z < z_\mathrm{max} \,\} ,
\tag{R4.3}
\end{equation*}

with ends within $10^{-9}$ m taken as one, here, in the stagger and in (R4.11). The kernel puts a mesh station at each of
them, so no element straddles a drop.

`PlyStack.keys_at` takes a ply to be present for $z_\mathrm s \le z < z_\mathrm e$, with positions within $10^{-9}$ m taken as one. A section cut of the
kernel includes $z = z_\mathrm e$ too, so the two differ at a drop station and at the tip (bug log
[PB-013](../d/D6_bug_log.md#pb-013)). The kernel has chosen the same half-open window for its cut, not
released yet, with one exception: a ply that runs to the end of the wall it lies on stays in a cut at that end.
`keys_at` keeps no such ply, because a stack does not know where a wall ends; ask it just inside the end.

### 3.2 The stagger across the wall

Order the rows from the face that keeps the widest ply. The rank $r_k$ of row $k$ is
the number of rows before it in that order that are present at the middle of its
span window, $\bar z_k = \tfrac12 (z_{\mathrm s,k} + z_{\mathrm e,k})$. Plies stop
together in steps of $p$:

\begin{equation*}
\sigma_k = \left\lfloor r_k / p \right\rfloor .
\tag{R4.4}
\end{equation*}

Assumption 2 means the plies on the widest side of a ply run past it, so its rank
holds along its whole window.

The thickness of one step at $z$ is $p$ times the mean thickness of the plies present
there, windows closed so that a ply counts at its own end,

\begin{equation*}
t_\mathrm{st}(z) = p \, \operatorname{mean}\{ t_k : z_{\mathrm s,k} \le z \le z_{\mathrm e,k} \} .
\tag{R4.5}
\end{equation*}

A ramp at ratio $R$ moves each step in by

\begin{equation*}
s_0(z) = R \, t_\mathrm{st}(z)
\tag{R4.6}
\end{equation*}

from the step before, which is a $1{:}R$ slope on the laminate surface.

Let $n(z)$ be the number of distinct steps present. To keep the stagger continuous,
$n$ is evaluated at the midpoint of each interval between window ends and interpolated
linearly between those midpoints. A drop then never widens the plies that remain.

Before a station where several plies stop together, $n(z)$ falls while all of them are still
there. So let $\sigma_\mathrm{d}(z)$ follow the deepest step present: its value in each interval at
the interval's midpoint, the larger of the two neighbours' values at the station between them, and
linear between those points. It is at least the deepest step of any ply present at $z$. The number of
steps to make room for is

\begin{equation*}
\hat n(z) = \max\bigl( n(z),\ \sigma_\mathrm{d}(z) \bigr) .
\tag{R4.12}
\end{equation*}

Where the steps stop one at a time, from $n_i$ to $n_i - 1$, the count never falls below
$n_i - 1 = \sigma_\mathrm{d}$, so $\hat n = n$. With $c$ ramped edges, sharing the
width the narrowest ply doesn't need evenly over $\hat n + 1$ gaps gives the most the host allows,

\begin{equation*}
s_W(z) = \frac{W(z) - w_\mathrm{min}}{c \, \bigl(\hat n(z) + 1\bigr)} ,
\tag{R4.7}
\end{equation*}

and the stagger is the smaller of the two, never negative:

\begin{equation*}
s(z) = \min\bigl( s_0(z),\ \max(s_W(z), 0) \bigr) .
\tag{R4.8}
\end{equation*}

Row $k$ stops

\begin{equation*}
\delta_k(z) = \sigma_k \, s(z)
\tag{R4.9}
\end{equation*}

in from each ramped edge. The deepest step is at most $\hat n$, so where (R4.7) governs
and $W \ge w_\mathrm{min}$, the narrowest ply keeps

\begin{equation*}
W - c\,\sigma_\mathrm{max}\, s \;\ge\; W - c\, \hat n\, s_W = \frac{W + \hat n\, w_\mathrm{min}}{\hat n + 1} \;\ge\; w_\mathrm{min} .
\tag{R4.10}
\end{equation*}

The slope reached is $R_\mathrm{eff}(z) = s(z) / t_\mathrm{st}(z)$. Where
$R_\mathrm{eff} < R$ the stagger had to tighten: the functions that make the extents warn, and the
report flags it.

### 3.3 Drops along the span

Plies that stop at one station drop together. The gap to the previous drop station of
the same stack must hold their ramp,

\begin{equation*}
z_b - z_a \;\ge\; R \sum_{k \,:\, z_{\mathrm e,k} = z_b} t_k ,
\tag{R4.11}
\end{equation*}

for consecutive drop stations $z_a < z_b$ below the stack's last station. A pair that
fails is reported, not changed.

## 4. Algorithm

| Function | Steps |
|---|---|
| windows of a group | (R4.1), (R4.2); sort ends, inner first |
| rows of a stack | each group's windows in order; layer keys numbered per book ply; thickness from the group or the book's $t_\mathrm p$ |
| drop stations | (R4.3) over one stack or several |
| stagger | ranks at window midpoints, (R4.4); $n(z)$ and $\sigma_\mathrm{d}(z)$ tables, (R4.12); (R4.5)–(R4.8) at each sample |
| extents | without a rule: one kernel `LayerExtent` per row and host, window $t$ range as given; with a rule: (R4.9) at the span samples, each ramped end an `Inset` in metres (a `TableLaw` where it varies), `mesh_lines` from the rule |
| reports | stagger report: $n$, $W$, $R$ and $R_\mathrm{eff}$ at each sample; span-drop report: pairs failing (R4.11) |

The span samples are every window end, the midpoints between them and the kernel
blade's stations inside the stack. `whole_ply_extents` adds the knots of the layer's thickness. The kernel interpolates the inset linearly between
them. A sample where the host is not on the blade has no width and is left out, as the
kernel leaves it out of an `Inset`; a ply with no other sample raises an error.

## 5. Implementation

(R4.1)–(R4.3) in {py:class}`~plybook.PlyGroup`, {py:meth}`~plybook.PlyStack.rows` and
{py:func}`~plybook.drop_stations`; (R4.4)–(R4.9) in {py:class}`~plybook.Stagger` and
{py:meth}`~plybook.PlyStack.extents`; $R_\mathrm{eff}$ in
{py:func}`~plybook.stagger_report`, and at the samples of the extents in
{py:meth}`~plybook.PlyStack.ramp_report` and `WholePlies.ramps`; (R4.11) in {py:func}`~plybook.span_drop_report`.

## 6. Limits

- Drops are evenly spaced within a group. An uneven schedule needs several groups, one
  per run of even spacing.
- The rank (R4.4) is taken at the middle of each window and assumes the inner plies
  drop first (assumption 2) and lie on the narrow side. A schedule that drops outer plies first, or any
  group with drops where the inside keeps the widest ply, would change a ply's rank along its window, which this
  rank does not follow. The plies left are then narrower than the rule asks for, and none may reach the edge.
  `Stagger.short` lists those spans, and the functions that make the extents warn
  (bug log [PB-020](../d/D6_bug_log.md#pb-020)).
- Each host is staggered on its own. Plies that run on from one host to the next, such as a skin on the panels and
  the caps, are ramped down at the joint between them, which is wrong. Give such a stack without a rule. Where the blade is
  given (`geo=`), the functions that make the extents warn when plies on both hosts reach the joint; without it they cannot see the joint
  (bug log [PB-019](../d/D6_bug_log.md#pb-019)).
- (R4.5) uses the mean ply thickness, so a step of mixed thicknesses ramps at $R$ on
  average, not ply by ply.
- The inset is sampled and interpolated linearly between samples, so between samples
  it follows $W(z)$ only to the accuracy of a chord, and so does the width (R4.10) keeps.
- (R4.11) compares consecutive drop stations of one stack only. The first drop is not
  checked against the start of its window, and drops of two stacks on the same host
  are not checked against each other.
- The stagger is in metres along the host. Its arc length, curvature and the ramp's
  out-of-plane shape are geometry, placed by the kernel.

## 7. Verification

[V4](../v/V4_ply_groups_and_drop_rules.md).

## 8. References

No reference beyond the definitions. The stagger reproduces the orchestrator's wall
laminate, from which it was ported (V4).
