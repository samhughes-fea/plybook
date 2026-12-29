# R2 · Ply count, areal mass and the ply table

## 1. Problem

From the thickness of a layer, find how many plies of the definition it holds; from a
stack of layers, find its mass per unit area. From the layers of a set of elements, find the
area, volume and mass of each ply.

## 2. Definitions and assumptions

1. A definition may carry a nominal cured ply thickness $t_\mathrm{p} > 0$.
2. A layer of thickness $t$ holds a whole number of plies, to a tolerance that covers
   cure variation and rounding in the kernel's thicknesses.
3. Every ply has the density $\rho$ of its material card, uniform through its thickness.

## 3. Derivation

The ply count of a layer is its thickness over the nominal ply thickness,

\begin{equation*}
\nu = t / t_\mathrm{p} ,
\tag{R2.1}
\end{equation*}

and the whole number nearest to it, with at least one ply,

\begin{equation*}
N = \max\bigl(1, \operatorname{round}(\nu)\bigr).
\tag{R2.2}
\end{equation*}

The count is accepted when $\nu$ lies within a relative tolerance of $N$,

\begin{equation*}
|\nu - N| \le \epsilon_\mathrm{r} N ,
\tag{R2.3}
\end{equation*}

and otherwise the layer is reported as not a whole number of plies. The default
$\epsilon_\mathrm{r} = 0.05$ accepts a layer within 5 % of a whole count.

The mass of a stack per unit area is the integral of density through its thickness,
which for piecewise-constant density is a sum over the layers,

\begin{equation*}
m_A = \int \rho \,\mathrm dz = \sum_{k=1}^{n} \rho_k t_k .
\tag{R2.4}
\end{equation*}

Every layer counts in (R2.4), structural or not: a bond line has mass even when
[R1](R1_binding.md) leaves it out of the stiffness. A limiting case: a single layer
gives $m_A = \rho t$.

**The ply table.** Element $e$ has area $A_e$ and holds ply $p$ with thickness $t_{pe}$. Where the ply covers only a
share of the element's width, the kernel reports its thickness times that share, so the element's area times $t_{pe}$ is
the ply's own volume there. Over the elements $E_p$ that hold the ply,

\begin{equation*}
A_p = \sum_{e \in E_p} A_e , \qquad V_p = \sum_{e \in E_p} A_e\, t_{pe} , \qquad m_p = \rho_p V_p .
\tag{R2.5}
\end{equation*}

The masses of all plies add up to $\sum_e A_e\, m_{A,e}$ with (R2.4). $A_p$ counts the whole of an element that the ply
covers in part, so it is at least the ply's own area.

## 4. Algorithm

| Function | Steps |
|---|---|
| ply count | look up the definition; refuse one with no $t_\mathrm{p}$; (R2.1), (R2.2); refuse when (R2.3) fails |
| areal mass | look up each key; (R2.4) |
| ply table | refuse lists of different lengths and a bad area; (R2.5) for each layer key; rows in the book's order, then by ply number |

## 5. Implementation

(R2.1)–(R2.3) in {py:meth}`~plybook.PlyBook.ply_count`; (R2.4) in
{py:meth}`~plybook.PlyBook.mass_per_area`; (R2.5) in {py:func}`~plybook.ply_table`.

## 6. Limits

- (R2.3) is relative to $N$, so the absolute tolerance grows with the count. Rounding
  already brings $|\nu - N|$ to at most $\tfrac12$, so from $N = 10$ (where
  $\epsilon_\mathrm{r} N = \tfrac12$ with the default) every thickness is accepted and
  the check no longer finds a layer that is not a whole number of plies. Pass a smaller
  $\epsilon_\mathrm{r}$ for thick layers.
- (R2.2) never returns zero: a layer much thinner than one ply is either counted as one
  (when within the tolerance) or refused.
- (R2.4) does not check that the keys and thicknesses have the same length; extra
  entries in the longer list are ignored. [R1](R1_binding.md)'s laminate builder does
  check.
- Resin-rich zones, ply overlaps and drop tapers are not modelled: the mass is that of
  the layer thicknesses as given.

## 7. Verification

[V2](../v/V2_ply_count_and_mass.md).

## 8. References

No reference beyond the definitions.
