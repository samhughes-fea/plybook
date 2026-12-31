# R6 · The design-variable map

## 1. Problem

Design moves the parameters of a ply group: its start, its end, the spacing of its
drops, its fibre angle and its size
([0004](../decisions/0004-generalised-section-model.md),
[0005](../decisions/0005-ply-book-sets-thickness.md)). A tool that uses the laminates
differentiates its result $J$ by the thickness and the angle of one ply of one element's
laminate. Find the rate of each of those plies, and of each drop station, with respect to
each group parameter $x$, so that the tool's derivatives chain onto the parameters.

## 2. Definitions and assumptions

1. A group has $N_0$ plies at $z_\mathrm s$, $N_1$ at $z_\mathrm e$ and $d = N_0 - N_1$
   drops ([R4](R4_ply_groups_and_drop_rules.md)). The counts $N_0$ and $N_1$ are held.
2. The group's **size** is $T = N_0\,t$, with $t$ the thickness of one of its plies. It is
   continuous: $t$ need not be the book's $t_\mathrm p$ until the design is rounded.
3. The kernel reports, for element $i$, the layers it carries and the share
   $\phi_{ik} \in (0, 1]$ of its width that layer $k$ covers. The layer's thickness there
   is $\tau_{ik} = \phi_{ik}\,t_k$.
4. A group's drops either fill its window, $\Delta = (z_\mathrm e - z_\mathrm s)/(d+1)$, and
   then $\Delta$ is not a variable, or the group sets $\Delta$, and then $z_\mathrm s$,
   $z_\mathrm e$ and $\Delta$ are independent.
5. The angle belongs to the book ply. Turning it turns every layer of that ply, in every
   group and stack.

## 3. Derivation

**Layers.** From $\tau_{ik} = \phi_{ik}\,t_k$,

$$
\frac{\partial \tau_{ik}}{\partial x} = \phi_{ik}\,\frac{\partial t_k}{\partial x}
  + t_k\,\frac{\partial \phi_{ik}}{\partial x} ,
\qquad
\frac{\partial t_k}{\partial T} = \frac{1}{N_0}
\tag{R6.1}
$$

for the plies of the group and zero for others. A layer's angle has the rate 1 with
respect to its ply's angle, and 0 where the kernel reports an angle from a fibre rule,
which replaces the ply's own.

**Drop stations.** The $j$-th drop lies at $z_j = z_\mathrm s + j\,\Delta$, and the plies
left stop at $z_\mathrm e$. With drops that fill the window,

$$
\frac{\partial z_j}{\partial z_\mathrm s} = 1 - \frac{j}{d + 1} , \qquad
\frac{\partial z_j}{\partial z_\mathrm e} = \frac{j}{d + 1} ,
\tag{R6.2}
$$

and with a spacing the group sets,

$$
\frac{\partial z_j}{\partial z_\mathrm s} = 1 , \qquad
\frac{\partial z_j}{\partial z_\mathrm e} = 0 , \qquad
\frac{\partial z_j}{\partial \Delta} = j .
\tag{R6.3}
$$

The start of every ply moves with $z_\mathrm s$ and the end of the plies left with
$z_\mathrm e$, each at rate 1. (R6.4)

**What a moving station changes.** A span end is a mesh station of the kernel, so an
element or a cut at a fixed $z$ holds a ply or does not. A start, an end or a spacing
therefore gives $\partial\phi_{ik}/\partial x = 0$ away from the stations: the change is at
the station. For $J = \int f(z)\,dz$ with $f$ a function of the stack at $z$, Leibniz' rule
gives, over the stations $z_q$ that move,

$$
\frac{dJ}{dx} = \int \sum_k \Bigl(\frac{\partial f}{\partial \tau_k}\frac{\partial \tau_k}{\partial x}
  + \frac{\partial f}{\partial \theta_k}\frac{\partial \theta_k}{\partial x}\Bigr) dz
  + \sum_q \bigl[f(z_q^-) - f(z_q^+)\bigr]\,\frac{\partial z_q}{\partial x} .
\tag{R6.5}
$$

**Edges across the wall.** With a drop rule, row $k$ stops $\delta_k = \sigma_k\,s$ in from
each ramped edge (R4.9). Its step $\sigma_k$ is held. Where the rule's own ramp is in force,
$s = s_0$ and from (R4.5) and (R4.6)

$$
\frac{\partial \delta_k}{\partial x} = \sigma_k\,R\,p\,
  \operatorname{mean}\Bigl\{\frac{\partial t_j}{\partial x} : \text{row } j \text{ present at } z\Bigr\} .
\tag{R6.6}
$$

Where the stagger is tightened to the host, $s = s_W$ and from (R4.7)

$$
\frac{\partial \delta_k}{\partial x} = -\sigma_k\,
  \frac{W - w_\mathrm{min}}{c\,(\hat n + 1)^2}\,\frac{\partial \hat n}{\partial x} .
\tag{R6.7}
$$

Here $\hat n$ is the larger of $n(z)$ and $\sigma_\mathrm{d}(z)$, (R4.12), and has the rate of the
larger. $n(z)$ is linear between the midpoints $m_i = \tfrac12 (q_i + q_{i+1})$ of the intervals
between window ends $q_i$. For $m_i \le z < m_{i+1}$ and the counts $n_i$ held,

$$
\frac{\partial n}{\partial x} = -\frac{n_{i+1} - n_i}{m_{i+1} - m_i}
  \Bigl[ m_i' + \frac{z - m_i}{m_{i+1} - m_i}\,(m_{i+1}' - m_i') \Bigr] ,
\qquad m_i' = \tfrac12 (q_i' + q_{i+1}') .
\tag{R6.8}
$$

$\sigma_\mathrm{d}(z)$ is linear between the midpoints and the stations between them, so its rate has
the same form with those knots, a station $q_i$ moving at $q_i'$.
$\partial \hat n/\partial x = 0$ before the first midpoint and after the last. Where plies that
start or stop together at some $q_i$ move at different rates, a new interval opens there
and $n(z)$ changes by a finite amount for any step, so (R6.8) has no value and the function
refuses.

**The share.** An edge that moves $\delta_k'$ metres in changes $\phi_{ik}$ in the elements it
crosses. That rate, per metre of each edge, is geometry (rule 16). The kernel reports
$\phi_{ik}$ but not its rate, so the second term of (R6.1) is not evaluated yet.

**Rounding.** A finished design becomes whole plies by the rule of R5: with $t_\mathrm p$ the
book's ply thickness,

$$
N_0^* = \Bigl\lfloor \frac{N_0\,t}{t_\mathrm p} + \tfrac12 \Bigr\rfloor , \qquad
N_1^* = \Bigl\lfloor \frac{N_1\,t}{t_\mathrm p} + \tfrac12 \Bigr\rfloor .
\tag{R6.9}
$$

Groups of one ply share their rounding, as layers do in [R5](R5_whole_plies.md): the same card,
$t_\mathrm p$, angle and role. At either end of a window, let the groups $j = 1, \dots, m$ on it,
the outermost first, be $c_j$ plies thick, and let $A$ be the groups of that ply whose windows span it and are longer, $c_a$ plies thick
there in the design and $n_a$ once rounded. Together the groups on the window get

$$
M = \max\Bigl(0,\ \Bigl\lfloor \sum_{a \in A} c_a + \sum_{j=1}^{m} c_j + \tfrac12 \Bigr\rfloor - \sum_{a \in A} n_a\Bigr)
\tag{R6.10}
$$

plies, shared as in (R5.7), except that no group ends with more plies than it starts with. A longer group whose drops
moved can leave $M$ outside the reach of (R5.7); the largest remainders then take further plies, or the smallest give
them up, the innermost first. A group
that shares its window with no other, and has no longer one over it, keeps (R6.9).

The window is kept. Drops that filled it fill it again; a spacing the group set becomes
$\Delta^* = d\,\Delta / d^*$, so the taper keeps its length. At the start of the window and
after its last drop the thickness is within $t_\mathrm p/2$ of the design, for the groups that share a
window as for one group. In between, the
drops stand elsewhere and the difference can be larger; its largest value is reported.

## 4. Algorithm

| Function | Steps |
|---|---|
| layer rates | rate of each row's thickness (R6.1); per element, look up each layer key among the rows; multiply by the share; refuse a partly covered layer whose edge moves; list each laminate once when the tool's laminate ids are given |
| station rates | (R6.2)–(R6.4) for each row's window ends; gather the keys that share a position and a rate |
| inset rate | the branch in force; (R6.6), or (R6.7) with (R6.8) |
| rounding | longest window first, (R6.9) for a group on its own and (R6.10) for groups that share; the difference on the intervals between both designs' window ends |

## 5. Implementation

{py:class}`~plybook.DesignVariable`, {py:class}`~plybook.DesignMap`
({py:meth}`~plybook.DesignMap.layer_rates`, {py:meth}`~plybook.DesignMap.station_rates`,
{py:meth}`~plybook.DesignMap.inset_rate`) and {py:func}`~plybook.round_to_whole_plies`;
(R6.6)–(R6.8) in {py:meth}`~plybook.Stagger.inset_rate`.

## 6. Limits

- A variable that moves a staggered edge through a partly covered layer is refused until
  the kernel reports the share's rate. Without a drop rule the map is complete.
- The rates hold within one design: at a step where a drop passes a cut, two drops change
  order or the stagger changes branch, the rate is one-sided.
- (R6.6) and (R6.7) are the rates of the rule at a fixed $z$. The extents carry the rule at
  their span samples and interpolate between them, so the rate is that of the extents only at a
  sample. A design should pass fixed samples (`zs=`) that include its analysis stations.
- Rounding holds the total of groups on one window at its ends. Inside a longer group's window it can
  miss by more than half a ply where the longer group's drops moved. The total is too thick where that group alone
  holds more plies than the total, and too thin where it holds fewer at the end of the short window than at its
  start, because no group ends with more plies than it starts with. A short group can vanish for it. Two groups of one ply whose
  windows overlap, neither spanning the other, are rounded one by one. As with layers (R5, section 5), two
  faces under 1.5 plies in total keep a ply on one face only, and the report says the other vanishes.
- Where a web splits a region, the kernel names its pieces `<region>:<piece>`. The stagger is that of
  the host the stack lies on, so $W$ is the region's width on every piece, or the piece's where the
  stack is given on the piece (`on=`).
- The stagger is that of the band the stack lies on. Give the map the `t_range` the extents were made with.
- The width $W$ is held: a change of the blade's shape is not a ply-group parameter.
- When a skin or cap layer thickens, its stack keeps its outer face and its middle moves
  inward by half the change. That is where the wall sits, not the laminate: a tool whose ply
  derivative holds the laminate's offset has to add it. The section model's does, and offers no
  offset derivative yet, so its ply-thickness derivatives must not be chained onto this map for
  skins and caps until it does. A web stays centred and needs nothing.

## 7. Verification

[V6](../v/V6_design_variable_map.md).

## 8. References

No reference beyond the definitions and Leibniz' rule.
