# D6 · Bug log

**Audience: internal.** The curated record of defects, by area, under the shared
[bug log rules](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/documentation.md#bug-and-feature-logs):
an entry is written when the defect is found (status **Open**, symptom, evidence,
issue), completed in the pull request that fixes it (root cause, fix, the test that
fails before the fix, status **Fixed**), and never deleted. GitHub Issues stays the
live tracker. An intended design change is not a bug. A pull request labelled `bug`
must change this page; the shared `conventional / bug-log` check fails it otherwise.

| ID | Area | Summary | Status | PR | Release |
|---|---|---|---|---|---|
| [PB-001](#pb-001) | ply book | A stagger is not tightened where a web splits the spar cap | Fixed | #90 | Unreleased |
| [PB-002](#pb-002) | ply book | `layer_rates` loses a moving edge's rate where the kernel rounds the layer's share | Open | – | – |
| [PB-003](#pb-003) | ply book | `layer_rates(on=[cap])` leaves out the elements on the cap's pieces | Fixed | #94 | Unreleased |
| [PB-004](#pb-004) | ply book | `layer_rates` judges a moving edge by the width of the cap's piece, not the cap | Fixed | #94 | Unreleased |
| [PB-005](#pb-005) | ply book | A tightened stagger leaves a ply too narrow where several plies stop together | Fixed | #96 | Unreleased |
| [PB-006](#pb-006) | ply book | Two layers of one material in a wall are rounded to whole plies one by one | Fixed | #100 | Unreleased |
| [PB-007](#pb-007) | ply book | `round_to_whole_plies` rounds groups of one ply one by one | Fixed | #101 | Unreleased |
| [PB-008](#pb-008) | ply book | `WholePlyRow.vanishes` misses a layer that tapers straight to nothing | Fixed | #102 | Unreleased |
| [PB-009](#pb-009) | ply book | Layers or groups that share a rounding do not always add up to their total | Fixed | #110 | Unreleased |
| [PB-010](#pb-010) | windIO reader | `book_from_windio` gives an off-axis layer on the suction side the wrong sign | Fixed | #116 | Unreleased |
| [PB-011](#pb-011) | ply book | `PlyBook.mass_per_area` leaves out layers when its two lists differ in length | Fixed | #117 | Unreleased |
| [PB-012](#pb-012) | windIO reader | `material_card` drops extra or conflicting elastic constants | Fixed | #118 | Unreleased |
| [PB-013](#pb-013) | ply book | A section cut exactly where plies end counts the plies that end there | Open | – | – |
| [PB-014](#pb-014) | ply book | `keys_at` gives both groups where they meet at one station but for round-off | Fixed | #131 | Unreleased |
| [PB-015](#pb-015) | ply book | Two ends at one station but for round-off count as two stations in a tightened stagger | Fixed | #131 | Unreleased |
| [PB-016](#pb-016) | ply book | A layer of half a ply over a whole number can lose that ply to round-off | Fixed | #144 | Unreleased |
| [PB-017](#pb-017) | ply book | A tightened stagger uses the width of the whole host, not of the band the plies lie on | Fixed | #145 | Unreleased |
| [PB-018](#pb-018) | ply book | `whole_ply_extents` tightens the stagger only at a layer's own ends and drops | Fixed | #145 | Unreleased |
| [PB-019](#pb-019) | ply book | A drop rule ramps the plies at a joint between two hosts that they run across | Open | – | – |
| [PB-020](#pb-020) | ply book | A stagger leaves the host's edge bare where the plies on the widest side stop first | Open | – | – |
| [PB-021](#pb-021) | ply book | A book ply named like a numbered layer key takes another ply's place | Fixed | #142 | Unreleased |
| [PB-022](#pb-022) | ply book | `book_from_materials` ignores an angle given for a name that is not in the book | Fixed | #142 | Unreleased |
| [PB-023](#pb-023) | reports | The ply table and the areal mass take a negative or NaN thickness | Fixed | #142 | Unreleased |

Areas: `PB` the ply book, its readers and its tables, `DC` documentation, `PK` packaging and releases.

No defect had been logged when the page was added (2026-12-05).

The first four share a cause. Where a web's foot falls inside a spar cap, the geometry
kernel splits the cap into pieces named `<cap>:<piece>`, and plybook reads the cap as one host.

(pb-001)=
## PB-001 · A stagger is not tightened where a web splits the spar cap

**Affected versions.** 0.2.0 and 0.3.0, and main until #90, for `PlyStack.extents(rule=, geo=)`; 0.3.0 and
main until #90 for `whole_ply_extents` with `rule=` and `geo=`. 0.1.0 has no `geo=`.
Issue [#88](https://github.com/samhughes-fea/plybook/issues/88).

**Symptom.** The ply edges are set too far in where the cap is in pieces, with no error or
warning.

**Root cause.** The kernel's `blade.host_width` gives NaN for the cap there. `Stagger.stagger`
took `min(s, max(room, 0))`, which returns the full ramp `s` when the room is NaN.

**Effect on results.** The plies are too narrow in every tool that takes the extents. It needs a
span sample of the stagger where the cap is split and a ramp that does not fit there. The law
is linear between samples, so the error reaches the samples on either side.
Any analysis given these extents inherits the fault. No known tool or stored result does (read from
their code, not rerun).

**Evidence.** Kernel gallery layout `2C-F-PA-0R`, cap `spar_cap_suction_surface_0`, split at
$z = 8.0$ m with 0.071 m over both pieces; six plies of 1 mm, three to 9 m and three to 8 m,
`DropRule(20.0)`. The innermost ply is inset 0.100 m from each edge at 8.0 m; R4's tightened
stagger gives 0.038 m. Without a blade, before the fix:

```python
import numpy as np
from laminate_constitutive_model import create_default_library
from plybook import DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack
from plybook.drops import Stagger

card = create_default_library().get("T300/5208")
book = PlyBook([PlyDefinition("uc", card, 0.0, ply_thickness=0.001)])
s = Stagger(PlyStack([PlyGroup("uc", 6, 0.0, 9.0, n_end=6)]).rows(book), DropRule(20.0))
s.stagger(4.0, 0.0708)  # 0.0051: tightened
s.stagger(4.0, np.nan)  # 0.0200: the full ramp, no error
```

**Way round it in 0.2.0 and 0.3.0.** Pass `zs=` with no sample where the cap is split.

**Fix.** The width of a cap in pieces is the sum over the pieces (`drops.py`). A sample where the
host is not on the blade is left out of the inset's law, as the kernel does, and a ply with no
sample left, or a NaN width given to `Stagger`, raises an error. Extents change only where the
stagger met a NaN width.

**Verification.** `tests/test_drops.py`:
`test_a_stagger_tightens_to_a_cap_that_a_web_splits`, on the blade above, and
`test_a_stagger_leaves_out_samples_where_the_host_is_absent`. Both fail before the fix.

**Kind of evidence.** The first is a numerical check of plybook against its own rule: the reference
is R4's stagger at the sum of the pieces' widths, which the test takes from the kernel's
`host_width` of each piece. Tolerance $10^{-6}$ relative (the `pytest.approx` default), because
both sides do the same arithmetic and differ only by round-off. No independent code, published
study or measurement checks it.

**Why the tests missed it.** The blade in the stagger tests has a cap that no web splits, and the
other tests give the width as a plain function, so no test met a NaN width.

**Similar code.** `whole_ply_extents` and `DesignMap.layer_rates` read the width the same way and
had the same fault; #90 fixes both. The search for other places that take a cap as one host found
PB-003 and PB-004.

(pb-002)=
## PB-002 · `layer_rates` loses a moving edge's rate where the kernel rounds the layer's share

**Affected versions.** Main only, since #77 (`0cdf1db`). No release has `DesignMap`.
Issue [#76](https://github.com/samhughes-fea/plybook/issues/76).

**Symptom.** `DesignMap.layer_rates` should refuse a variable that moves a staggered edge through a
partly covered layer (R6, section 6). It judges that by a share below 1. The kernel's shell mesh
rounds a share within 1 % of none or all: with `mesh_lines="all"`, and since kernel 0.9.19 with
`"span"` too on a cap in pieces. A share rounded to 1 passes as fully covered, and a layer
rounded to none has no key, so there is no error in either case.

**Effect on results.** The gradient of a shell model with respect to a ply group's size, start,
end or drop spacing misses the part of that edge. Section cuts do not round.

**Evidence.** With the book above:

```python
from plybook import DesignMap, DesignVariable

m = DesignMap(PlyStack([PlyGroup("uc", 6, 0.0, 9.0, n_end=2)]), book, rule=DropRule(20.0))
size = DesignVariable(0, "thickness")
m.layer_rates(size, [("uc#2",)], [(0.995,)], 1.0)  # NotImplementedError, as intended
m.layer_rates(size, [("uc#2",)], [(1.0,)], 1.0)    # a rate without the edge's part
```

On the blade of PB-001 (kernel main `a4687e0`, `h=0.4`, `"span"`) both kinds of rounding occur
as a layer's edge is swept across the split.

**Why the tests missed it.** The rates are compared with differences on section cuts only, which do
not round. No test takes the shares of a shell mesh.

**Similar code.** `layer_rates` is the only place that judges by the share.

**Check that will catch it.** None yet. It comes with the fix: the rates on a shell mesh with rounded
shares.

**Planned fix.** With the rest of plan step P10: read the kernel's `layer_share_rates` and its
`rounded` flag, not the share.

(pb-003)=
## PB-003 · `layer_rates(on=[cap])` leaves out the elements on the cap's pieces

**Affected versions.** Main only, from #77 (`0cdf1db`) to #94, with kernel 0.9.19 or later, whose layer
reports reach the pieces. Issue [#91](https://github.com/samhughes-fea/plybook/issues/91).

**Symptom.** `on=` is compared with each element's full host name, so `<cap>:<piece>` does not
match the cap, and the element is skipped without an error.

**Effect on results.** Thickness rates with `on=` are missing for those elements or wall
segments. Without `on=` they are all there. Angle rates do not use `on=`.

**Evidence.** On a section cut of the blade of PB-001 at $z = 8.0$ m, 29 segments carry the ply:
29 rates without `on=`, none with it. With the book above:

```python
m = DesignMap(PlyStack([PlyGroup("uc", 6, 0.0, 9.0, n_end=6)]), book)
m.layer_rates(size, [("uc#1",)], [(1.0,)], 1.0, hosts=["cap:bay_3"], on=["cap"])  # ()
```

**Why the tests missed it.** The test of `on=` uses hosts with whole names, and the kernel release
CI installs (0.9.18) does not report pieces.

**Similar code.** `on=` is the only place that compares host names. The width of a piece's host is
PB-004.

**Fix.** A region named in `on` takes in its pieces (`design.py`). A piece named in `on` stands for
itself.

**Verification.** `tests/test_design.py`: `test_a_region_named_in_on_takes_in_its_pieces`, which fails
before the fix. Kind of evidence: equations, the exact list of elements reached; the hosts are given
by hand, because CI's kernel (0.9.18) does not report layers on pieces.

(pb-004)=
## PB-004 · `layer_rates` judges a moving edge by the width of the cap's piece, not the cap

**Affected versions.** Main only, from #77 (`0cdf1db`) to #94, with a map made with `geo=` and kernel
0.9.19 or later, whose layer reports name the pieces.
Issue [#91](https://github.com/samhughes-fea/plybook/issues/91).

**Symptom.** An element on `<cap>:<piece>` is given the width of its piece. The stagger was built
on the whole cap. Where the ramp fits the cap and not the piece, the edge is taken as held by the
host, so a change of ply thickness seems not to move it, and there is no error.

**Effect on results.** The rate with respect to a group's size misses the edge's part in those
elements.

**Evidence.** The blade of PB-001 at $z = 8.0$ m: the cap is 0.071 m wide, its pieces 0.029 m and
0.042 m. Six plies of 1 mm, `DropRule(4.0)`, a layer with a share of 0.5. With the cap as host
`layer_rates` raises `NotImplementedError`, as intended. With either piece as host it returns the
thickness rate alone.

**Why the tests missed it.** As PB-003: no test has a cap in pieces in a design map. It was found by
the search for code similar to PB-001.

**Similar code.** `PlyStack.extents` and `whole_ply_extents` take the host the caller names, so they
use the whole cap's width.

**Fix.** The edge is judged by the width of the host the stack lies on: the cap, or the piece where
`on` names the piece. Where `on` is not given it may be either, and the rate is refused if the edge
moves on one of them.

**Verification.** `tests/test_design.py`:
`test_a_moving_edge_on_a_piece_is_judged_by_the_width_of_the_cap`, which fails before the fix. Kind of
evidence: equations. The edge's rate on the whole cap is (R6.6) by hand, and the refusal is exact.

(pb-005)=
## PB-005 · A tightened stagger leaves a ply too narrow where several plies stop together

**Affected versions.** 0.2.0 and 0.3.0, and main until #96, wherever a `DropRule` is tightened to a host.
Issue [#93](https://github.com/samhughes-fea/plybook/issues/93).

**Symptom.** A ply is left narrower than the rule's `min_width`, or its two edges cross. plybook gives no
error. The kernel refuses a ply whose edges cross (`t_range gives t0 >= t1 at some z`) when it is
meshed or cut; one that is only too narrow goes through.
It needs a host narrow enough to tighten the stagger, and several plies that stop (or start) at one
station with a short interval beyond it. A single `PlyGroup` kept its width in the cases tried.

**Effect on results.** The laminate is too thin near that station. Any analysis given these extents
inherits the fault. No known stored result is affected (read from code, not run). Layups without a
drop rule are not affected (run).

**Evidence.** With the book of PB-001:

```python
w = 0.0708
rows = PlyStack([PlyGroup("uc", 3, 4.0, 8.0, n_end=3), PlyGroup("uc", 3, 4.0, 9.0, n_end=3)]).rows(book)
w - 2 * Stagger(rows, DropRule(20.0)).inset(0, 8.0, w)                  # -0.0062: the edges cross
w - 2 * Stagger(rows, DropRule(20.0, min_width=0.02)).inset(0, 8.0, w)  #  0.0156, below 0.02
```

Both values are from before the fix. After it they are 0.0118 and 0.0285.

**Root cause.** The room is shared over $n(z) + 1$ gaps, (R4.7), with $n(z)$ interpolated between the
midpoints of the intervals. Before a station where several plies stop, $n(z)$ is already well below
the number of steps still there, 3.6 instead of 6 above. (R4.10) takes the deepest step to be at most
$n - 1$, which the interpolated count does not keep.

**Why the tests missed it.** The minimum width is tested on one group and at one station away from a
drop. The stagger's reference is the code it was ported from, which has the same rule.

**Similar code.** `extents` and `whole_ply_extents` both use `Stagger`. No other code shares the width.

**Fix.** The room is shared over at least one gap more than the deepest step still there needs, (R4.12),
held up to the station where the plies stop and let go linearly after it (`drops.py`). The rates of the
design map follow. Layups move only where two or more steps stop or start at one station on a host that
tightens the stagger. The plies there get wider and the ramp steeper.

**Verification.** `tests/test_drops.py`: `test_plies_that_stop_together_keep_the_minimum_width` and
`test_every_ply_keeps_the_minimum_width` (160 made-up stacks); both fail before the fix.
`tests/test_design.py`: `test_inset_rates_where_several_plies_stop_together`. Kinds of evidence:
equations ((R4.7) by hand, the bound (R4.10)) and numerics (the rates against differences). There is
no independent code: the implementation the stagger was ported from has the same rule.

(pb-006)=
## PB-006 · Two layers of one material in a wall are rounded to whole plies one by one

**Affected versions.** 0.3.0, and main until #100, for `whole_ply_extents`. 0.2.0 does not have it.
Issue [#97](https://github.com/samhughes-fea/plybook/issues/97).

**Symptom.** Where a windIO table splits one material into two layers of a wall, such as the two
faces of a web or the outer and inner skin, each layer is rounded on its own and the rounding errors
add up. There is no error or warning, and the report bounds each layer, not the wall.

**Effect on results.** The wall has up to one ply too many or too few, where the nearest whole number
is never more than half a ply from the file. Any analysis given these extents inherits it: mass,
stiffness and loads by self-weight. Walls with one layer of each material are not affected.

**Evidence.** Two faces of 1.5 mm in 1 mm plies, numbers made up:

```python
from implicit_geometry_kernel.structure import LayerExtent
from laminate_constitutive_model import create_default_library
from plybook import PlyBook, PlyDefinition, whole_ply_extents

card = create_default_library().get("T300/5208")
book = PlyBook([PlyDefinition(n, card, 45.0, ply_thickness=0.001) for n in ("front", "back")])
web = [LayerExtent(n, "web", (0.0, 1.0), 0.0015, (0.0, 1.0), position=p, layer=n)
       for n, p in (("front", 2.0), ("back", 1.0))]
len(whole_ply_extents(web, book).extents)  # 4 plies, 4 mm, for the file's 3 mm (3 plies after the fix)
```

**Root cause.** The count (R5.1) was taken layer by layer, and nothing looked at the wall's total.

**Why the tests missed it.** Every test had one layer of a material on a host. The bound they
check, half a ply, is a bound on the layer.

**Similar code.** `round_to_whole_plies` has the same fault for a design's ply groups: PB-007. No other
code turns a thickness into plies: `PlyBook.ply_count` counts one layer and refuses a part ply.

**Fix.** Layers of one ply on one band of a wall share the nearest whole number of their total,
(R5.6) and (R5.7), an odd ply between equal faces going to the outer one (`whole_plies.py`).
`WholePlies.splits` reports where a layer has another count for it. **Layups with split layers move**,
by at most one ply in each layer; walls without them do not.

**Check that now catches it.** The total of a wall against the file's, along a tapering wall
with two faces.

**Verification.** `tests/test_whole_plies.py`:
`test_two_faces_of_one_material_round_to_the_nearest_whole_wall` and
`test_a_tapering_wall_is_never_more_than_half_a_ply_from_the_file`, which fail before the fix, and
`test_walls_without_split_layers_round_each_layer_on_its_own`. Kind of evidence: equations, by hand and
against the bound of R5; no independent code, published study or measurement.

(pb-007)=
## PB-007 · `round_to_whole_plies` rounds groups of one ply one by one

**Affected versions.** Main only, from #77 (`0cdf1db`) to #101. No release has `round_to_whole_plies`.
Issue [#98](https://github.com/samhughes-fea/plybook/issues/98).

**Symptom.** As PB-006, for a design: two groups of one ply in a stack are each rounded on their own.

**Effect on results.** The rounded stack can be one ply too thick or too thin. No default result
uses it.

**Evidence.** A stack of a 1.5 mm face, a core and a 1.5 mm face, in 1 mm plies, is rounded to two
plies a face: 4 mm for 3 mm. The script is on the issue.

**Why the tests missed it.** They round stacks with one group of each ply.

**Root cause.** The plies at the start and the end of a group were rounded group by group, (R6.9).

**Similar code.** Found by the search for code similar to PB-006. No other code turns a thickness into plies.

**Fix.** Groups of one ply share the nearest whole number of their total at both ends of their window,
(R6.10), an odd ply between equal groups going to the outer one (`design.py`). Stacks with two or more
groups of one ply move; others do not.

**Check that now catches it.** The plies of a stack at the ends of its windows against the design's total.

**Verification.** `tests/test_design.py`: `test_groups_of_one_ply_round_to_the_nearest_whole_stack`, which fails
before the fix, `test_a_short_group_takes_what_the_longer_one_leaves` and
`test_other_groups_round_on_their_own`. Kind of evidence: equations, by hand and against the bound of half a ply.

(pb-008)=
## PB-008 · `WholePlyRow.vanishes` misses a layer that tapers straight to nothing

**Affected versions.** 0.3.0, and main until #102. Issue [#99](https://github.com/samhughes-fea/plybook/issues/99).

**Symptom.** `vanishes` is false for a layer whose thickness runs straight from half a ply or more to
zero, though it has no ply over the last part.

**Effect on results.** None on the plies, positions or thicknesses. The flag in the report is wrong.

**Evidence.** 2 mm tapering to nothing over 1 m in 1 mm plies: the last ply ends at 0.75 m and the
flag is false. The script is on the issue.

**Root cause.** The flag looked for a thickness strictly between nothing and half a ply at the samples and
the half-ply crossings. On a straight run to zero none of them has one.

**Why the tests missed it.** They taper a layer to a thin end, not to nothing.

**Similar code.** `round_to_whole_plies` judges its flag between the drops, and is right. Layers that share their
rounding (PB-006) were already judged between crossings.

**Fix.** The flag is judged on the spans between crossings (`whole_plies.py`).

**Check that now catches it.** The flag against the span that ply 1 covers.

**Verification.** `tests/test_whole_plies.py`:
`test_a_layer_that_tapers_straight_to_nothing_is_reported_as_vanishing`, which fails before the fix. Kind of evidence:
equations, exact.

(pb-009)=
## PB-009 · Layers or groups that share a rounding do not always add up to their total

**Affected versions.** Main only: `round_to_whole_plies` from #101 to #110, and `whole_ply_extents` from #100
(`e711f33`) to #110. No release has either. Issue [#108](https://github.com/samhughes-fea/plybook/issues/108).

**Symptom.** Two or more groups on one window, inside a longer group's window, come out a ply or more off the total
(R6.10) gives them. So do two or more layers on one band that lies under two wider bands that overlap, against (R5.6).
There is no error. The report's differences are right, layer by layer and group by group.

**Effect on results.** The laminate there is too thin or too thick, mostly by one ply and by up to about 1.7 in the stacks
tried. Walls whose bands are the same, side by side or one inside the other are not affected (3000 made-up walls, run).
No known stored result is affected (layups read, not rerun).

**Evidence.** Numbers made up, 1 mm plies in the book of PB-001:

```python
from plybook import round_to_whole_plies

groups = [PlyGroup("uc", 1, 2.0, 6.0, n_end=1, thickness=0.0008), PlyGroup("uc", 2, 2.0, 6.0, n_end=2, thickness=0.0013),
          PlyGroup("uc", 3, 0.0, 12.0, n_end=0, thickness=0.0018)]
out = round_to_whole_plies(PlyStack(groups), book)
[g.n_start for g in out.stack.groups]  # [1, 3, 5]: 8 plies at 2 m for the design's 8.8
```

After the fix the groups have 2, 3 and 5 plies: 9 at 2 m, where the longest is down to 4. For layers: 1.5 mm on the bands 0 to 0.6
and 0.4 to 1, and two of 1 mm on 0.45 to 0.55, are 5 mm at the middle and had 6 plies there.

**Root cause.** The total was shared as each one's whole plies and at most one more. A longer group whose drops
moved, or two wider layers rounded one by one, can leave more than that, or less than the whole plies.

**Why the tests missed it.** The short windows in them hold one group, and the narrow bands one layer.

**Similar code.** Layers and groups use the same function, so one fix covers both. No other code shares a total.

**Fix.** The sharing goes on until the total is reached. Where the whole plies are more than the total, plies come off
the smallest remainders, the innermost first (`_share` in `whole_plies.py`).

**Check that now catches it.** The total at the start of every window of 1500 made-up stacks.

**Verification.** `tests/test_rounding_conserves.py`: `test_groups_inside_a_longer_ones_window_take_all_it_leaves`,
`test_groups_on_one_window_have_the_nearest_total_at_its_start` and
`test_layers_under_two_overlapping_ones_take_what_they_leave`; all fail before the fix. Kinds of evidence:
equations ((R6.10) and (R5.6) by hand) and numerics (the made-up stacks).

(pb-010)=
## PB-010 · `book_from_windio` gives an off-axis layer on the suction side the wrong sign

**Affected versions.** 0.2.0, 0.3.0, and main until #116. Issue [#111](https://github.com/samhughes-fea/plybook/issues/111).

**Symptom.** A layer whose windIO `fiber_orientation` is not 0° or 90° has its fibres turned towards the trailing edge
on the suction side, where the file means the leading edge. There is no error or warning.

**Effect on results.** Two caps at one windIO angle are a mirrored pair, which couples bending with twist. plybook makes
them a helical pair, which couples stretching with twist. Layers at 0° or 90° and isotropic materials are not affected.
The example blades in the windIO repository have no other angles. No known stored result is affected.

**Evidence.** The script in #111, numbers made up: a layer at 10° on both caps points towards the trailing edge on the
suction cap (chordwise part of the fibre +0.175) and towards the leading edge on the pressure cap (-0.175).

**Root cause.** windIO counts an angle positive towards the leading edge on either surface. A book's angle is
counter-clockwise about the outward normal (R1), and that normal points the other way on the other side of the blade. R3
took the two conventions to be the same, and the reader passes the angle on unchanged.

**Why the tests missed it.** They compare the angle with the number in the file, and not the direction of the fibre on a
blade with what the file means.

**Similar code.** The angle of a `PlyGroup` or a `PlyDefinition` built by hand is defined about the outward normal, so it
is right as given. Fibre rules are evaluated by the kernel in the same frame.

**Fix.** A layer whose sign matters becomes two plies, one for each side of the blade, with the sign of (R3.4).
`key_by_surface` gives the kernel's extents the key of their side, and `whole_ply_extents` does so itself. On a web, where
windIO gives an angle no direction, the rule is (R3.5): positive towards the pressure side, with a warning.

**Check that now catches it.** The direction of the fibre on every element of both caps of a kernel blade, against the
schema's definition.

**Verification.** `tests/test_windio.py`:
`test_a_positive_windio_angle_turns_the_fibre_towards_the_leading_edge_on_both_sides`; it fails before the fix. Kind of
evidence: equations.

(pb-011)=
## PB-011 · `PlyBook.mass_per_area` leaves out layers when its two lists differ in length

**Affected versions.** 0.1.0, 0.2.0, 0.3.0, and main until #117. Issue [#112](https://github.com/samhughes-fea/plybook/issues/112).

**Symptom.** With more layer keys than thicknesses, or the reverse, the extra ones are left out and the mass is too
small, with no error. R2 listed it as a limit.

**Effect on results.** Only a caller that passes lists of different lengths. No known stored result is affected.

**Evidence.** The script in #112: two layers and one thickness give the first layer's mass.

**Root cause.** The two lists are paired with `zip`, which stops at the shorter one.

**Why the tests missed it.** The behaviour was written down as a limit and not tested.

**Similar code.** `PlyBook.laminate`, `ply_table` and `DesignMap.layer_rates` pair such lists too, and all
three refuse different lengths.

**Fix.** `mass_per_area` raises a `ValueError` with the two lengths, as `laminate` does.

**Verification.** `tests/test_book.py`: `test_areal_mass_refuses_lists_of_different_lengths`, which is also the check that
now catches it; it fails before the fix. Kind of evidence: equations.

(pb-012)=
## PB-012 · `material_card` drops extra or conflicting elastic constants

**Affected versions.** 0.2.0, 0.3.0, and main until #118. Issue [#113](https://github.com/samhughes-fea/plybook/issues/113).

**Symptom.** A windIO material marked isotropic that lists different values takes the first in every direction. An
orthotropic one that lists more than three keeps the first three. Neither gives an error.

**Effect on results.** Only a file with such a fault. No known stored result is affected.

**Evidence.** The script in #113: `E` of 40, 10 and 10 GPa on a material marked isotropic gives 40 GPa in every direction.

**Root cause.** One helper read both kinds of material. It checked that there were enough values, and kept the ones it
needed.

**Why the tests missed it.** They cover too few values, not too many.

**Similar code.** The isotropic strengths were read by the same helper, and are refused in the same way now. An
orthotropic material's strengths are left off the card where fewer than the in-plane ones are given, as R3 says.

**Fix.** `material_card` refuses both, naming the material and the constant. A list of equal values for an isotropic
material is still taken, and so is a single shear strength for an orthotropic one.

**Verification.** `tests/test_windio.py`: `test_an_isotropic_material_with_conflicting_values_is_refused` and
`test_an_orthotropic_material_with_more_than_three_values_is_refused`, which are also the checks that now catch it; both
fail before the fix. Kind of evidence: equations.

(pb-013)=
## PB-013 · A section cut exactly where plies end counts the plies that end there

**Affected versions.** 0.1.0, 0.2.0, 0.3.0 and main, with kernels 0.9.12 to
0.9.19. Issue [#127](https://github.com/samhughes-fea/plybook/issues/127).

**Symptom.** A section cut at a span station where plies end has those plies as well as the ones that go on or start
there. `PlyStack.keys_at` leaves them out at the same station. There is no error or warning.

**Effect on results.** The section at that station is too thick and too stiff. Where a group of plies ends and
the next one starts, the wall has both: with the numbers below, twice the plies. A single drop adds one ply. The
thin-walled and the solid section get the same extra plies, so comparing the two does not show it. Shell meshes
are right when the mesher is given the extents (`sub_partitions=`). A
layered solid mesh raises an error. A beam with a node at every drop and its sections cut at
mid-element is not affected either. Whether a stored result is affected is not known yet.

**Evidence.** The script in #127, numbers made up: twelve 1 mm plies in a cap from 0 to 3 m and twelve from 3 to 6 m. The
cut has 12 plies at 3 m - 1e-6 m and at 3 m + 1e-6 m, and 24 at 3 m. `keys_at` gives 12 at all three.

**Root cause.** In the geometry kernel, under its number BG-336: a cut takes a ply to be there at both its ends, so two that
meet at the cut both count. It reaches the cut's `layer_assignment` and `point_layers`, and `section_solid_mesh` with
extents from kernel 0.9.18. By reading the code, not by running it, the layer rates on a cut follow the same rule.
`keys_at` takes a ply from its start up to, not including, its end.

**Why the tests missed it.** They cut 0.05 m to either side of a drop station and never at one.

**Similar code.** Without `sub_partitions=`, a shell element whose middle is exactly at a ply's end has both plies too; the
mesh lists it in `straddles`. At the tip `keys_at` gives no plies, where the kernel's cut still has them. The
samples of a stagger include both ends on purpose, so that a ply's inset is set at its own end.

**Check that will catch it.** None yet for a cut at the station itself. It comes with the fix.
`test_a_cut_just_beside_a_drop_has_the_plies_of_keys_at` checks the workaround. Kind of evidence: code to code.

**Fix.** Not made yet. It belongs in the kernel (implicit-geometry-kernel #766), which has chosen its rule: a layer counts for
$z_\mathrm s \le z < z_\mathrm e$, and at $z_\mathrm e$ only where its own wall ends there (the blade's tip, or the end of a web, cap or
skin bay). It is not merged; it is meant for kernel 0.9.20.

`keys_at` already follows it at every ply end inside a wall. It differs in two places. At the end of a wall it gives
no plies where the cut keeps those that reach it: the stack does not know where a wall ends, so its docstring, R4 and U3 say to ask
just inside. Where two ends are one station but for round-off it gave both plies until
[PB-014](#pb-014) was fixed. This was checked on single drops, handovers and staggered plies on one spar cap, on kernel
0.9.19 with the rule patched in, not on the kernel's own fix.

When the kernel releases it: move the pin, cut at the station itself in
`test_a_cut_just_beside_a_drop_has_the_plies_of_keys_at`, take the warning out of U3 for that version and later, and close this entry.
Until then, cut about 1e-6 m to the side of the station that the
section stands for ([U3](../u/U3_handing_laminates_to_the_tools.md)).

(pb-014)=
## PB-014 · `keys_at` gives both groups where they meet at one station but for round-off

**Affected versions.** 0.1.0, 0.2.0, 0.3.0, and main until #131. Issue [#129](https://github.com/samhughes-fea/plybook/issues/129).

**Symptom.** Where one group of plies ends and the next starts at the same station, but the two numbers differ in their last
digits (`0.1 + 0.2` and `0.3`), `PlyStack.keys_at` at that station gives both groups. A gap of that size gives neither. There is
no error.

**Effect on results.** Only a call within about 1e-9 m of such a station; the laminate made from it has twice the plies, or none.
`extents` does not use `keys_at`, so the plies handed to the kernel are right. No known stored result is affected.

**Evidence.** The script in #129: twelve plies everywhere, and `keys_at` gives 12, 24 and 12 at 0.299999, 0.3 and 0.300001 m.

**Root cause.** `keys_at` compares positions exactly. The design map and the kernel's cuts take positions within 1e-9 m as one.

**Why the tests missed it.** They ask at least 1e-6 m from a station, or at stations whose numbers are exact.

**Similar code.** `_present` in the design map has the tolerance. `_profile` there compares exactly, but only at the middle of a
span, where round-off does not matter. The stagger and the span-drop report had the fault: [PB-015](#pb-015).

**Fix.** `keys_at` counts a ply for $z_\mathrm s - \epsilon \le z < z_\mathrm e - \epsilon$ with $\epsilon = 10^{-9}$ m, the kernel's
tolerance and the design map's (`groups.py`). What it returns changes only within $10^{-9}$ m of a ply's start or end.

**Check that now catches it.** The plies at a handover whose two numbers differ by round-off, overlapping and with a gap.

**Verification.** `tests/test_groups.py`:
`test_groups_that_meet_at_one_station_but_for_round_off_hand_over_there`, which fails before the fix both ways round. Kind of
evidence: equations, exact membership.

(pb-015)=
## PB-015 · Two ends at one station but for round-off count as two stations in a tightened stagger

**Affected versions.** 0.2.0, 0.3.0, and main until #131. 0.1.0 has no drop rule. Issue [#132](https://github.com/samhughes-fea/plybook/issues/132).

**Symptom.** Where two groups end or start at one station, but the two numbers differ in their last digits, a tightened stagger
changes over at once beyond the station instead of along the interval. `span_drop_report` can list a pair of drops that is not
there, and `drop_stations` one station twice. There is no error.

**Effect on results.** The plies' edges beside such a station, in every tool that takes the extents: only with a `DropRule` tightened to
the blade, and only where a span sample, such as a blade station, lies in the half interval beside it. On main every ply keeps the
rule's minimum width. Whether a stored result is affected is not known yet.

**Evidence.** The script in #132: on a host 0.1 m wide the stagger 0.05 m past the station is 0.0071 m where the two numbers are equal
and 0.0167 m where they differ by $6 \times 10^{-17}$ m.

**Root cause.** The stagger's table has a point at the middle of every interval between ends, and the ends were compared exactly. Two
numbers for one station made an interval of no length, whose point ends the change-over there. The report and the
lists of stations put numbers together by rounding them to $10^{-12}$ m, which can separate two that are one floating-point step apart, and the
report compared the last station exactly.

**Why the tests missed it.** Their groups have the same number for a station they share.

**Similar code.** The rank (R4.4) compared the middle of a window with the other ends exactly, and a sample at a ply's own end
could be left out; both have the tolerance now. `DesignMap.station_rates` still puts stations together by rounding: it can
list one in two rows, but the sum of the rates is right.

**Fix.** Ends within $10^{-9}$ m are one station in the stagger, the span-drop report, the span samples and both `drop_stations`
(`_one_station` in `drops.py`). Layups move only where two ends differ by less than that and are not equal.

**Check that now catches it.** 200 made-up stacks whose groups share stations, against the same stacks with every number moved by a few
floating-point steps.

**Verification.** `tests/test_drops.py`: `test_a_stagger_takes_ends_at_one_station_but_for_round_off_as_one`,
`test_round_off_in_the_stations_does_not_move_a_stagger` and `test_span_drops_at_one_station_but_for_round_off_are_one`;
`tests/test_groups.py`: `test_a_station_given_twice_with_round_off_is_listed_once`. All fail before the fix. Kinds of evidence: equations
((R4.7) and (R4.12) by hand) and numerics (the made-up stacks, $10^{-9}$ relative for round-off).

(pb-016)=
## PB-016 · A layer of half a ply over a whole number can lose that ply to round-off

**Affected versions.** 0.3.0, and main until #144, for `whole_ply_extents`; main only, from #77 to #144, for `round_to_whole_plies`. Issue [#133](https://github.com/samhughes-fea/plybook/issues/133).

**Symptom.** (R5.1) rounds a half up. A thickness of exactly $k + \tfrac12$ plies divided by the ply thickness can come out one
floating-point step below the half, and then it goes down. Whether the layer gets the ply depends on its decimals. There is
no error or warning.

**Effect on results.** One ply too few against the documented rule, wherever such a layer is $k + \tfrac12$ plies thick. It is still
within half a ply of the file, and the report gives the difference. Whether a stored result is affected is not known yet: any
blade with whole plies and a thickness of an exact half can be.

**Evidence.** The script in #133, numbers made up. 1.5 plies give 2 where the numbers are 0.0015 and 0.001 m, and 1 where they are 0.00015 and 0.0001 m.

**Why the tests missed it.** They round halves of a 1 mm and a 0.5 mm ply, whose quotients are exact.

**Similar code.** Totals shared by several layers or groups have a tolerance of $10^{-9}$ ply already. The count of a layer or
group on its own is the only place without it.

**Root cause.** The count was `floor(T / t_p + 0.5)`, and a decimal thickness over a decimal ply thickness is not exact.

**Fix.** The nearest whole number has the tolerance of $10^{-9}$ ply everywhere (`_nearest` in `whole_plies.py`). **Layups move** only
where a layer or group on its own is within $10^{-9}$ ply below $k + \tfrac12$ plies: it gains one ply there.

**Check that now catches it.** Every half from $\tfrac12$ to $19\tfrac12$ plies of nine ply thicknesses.

**Verification.** `tests/test_whole_plies.py`: `test_a_half_ply_rounds_up_whatever_the_decimals`, which fails before the fix, and
`test_a_thickness_below_a_half_by_more_than_round_off_rounds_down`. Kind of evidence: equations, exact counts.

(pb-017)=
## PB-017 · A tightened stagger uses the width of the whole host, not of the band the plies lie on

**Affected versions.** 0.2.0, 0.3.0, and main until #145, with `rule=` and `geo=`. Issue [#134](https://github.com/samhughes-fea/plybook/issues/134).

**Symptom.** Where the plies lie on a part of a host (`t_range=`, or the arc window of a windIO layer), the stagger is tightened to
the width of the whole host. The narrowest ply is left narrower than the rule's `min_width`, and the ramp report has the wrong ramp or none.
The kernel refuses a ply only where its edges cross.

**Effect on results.** The plies are too narrow on a band narrower than its host. Plies on a whole host, and layups without
`geo=`, are not affected. No known stored result is affected (a search of the callers' code found no drop rule with `geo=`; not rerun).

**Evidence.** The script in #134, numbers made up. On a band 0.053 m wide the narrowest ply is 0.023 m, for a `min_width` of 0.04 m.

**Why the tests missed it.** Every test of a tightened stagger lays the plies on the whole host.

**Similar code.** `PlyStack.extents`, `ramp_report`, `whole_ply_extents` and `DesignMap.layer_rates` share the width and the fault.

**Root cause.** The width law of the stagger read the host's width and was not given the band.

**Fix.** The width is that of the band `t_range` on the host at each sample, for bands given by numbers, span laws or a distance in
metres (`_band_width` in `drops.py`). `DesignMap` takes the `t_range` of the extents. **Layups move** only with a `rule` and `geo=`, where the
plies lie on a part of a host and the ramp does not fit that part: the plies get wider and the ramp steeper.

**Verification.** `tests/test_drops.py`: `test_a_stagger_tightens_to_the_band_the_plies_lie_on`; `tests/test_design.py`:
`test_a_moving_edge_on_a_band_is_judged_by_the_width_of_the_band`. Both fail before the fix, and are the checks that now catch it. Kind of evidence:
equations, (R4.7) by hand on the width the kernel gives, $10^{-9}$ relative for round-off.

(pb-018)=
## PB-018 · `whole_ply_extents` tightens the stagger only at a layer's own ends and drops

**Affected versions.** 0.3.0, and main until #145, with `rule=` and `geo=`. Issue [#135](https://github.com/samhughes-fea/plybook/issues/135).

**Symptom.** The host's width is read at the layer's thickness knots and ply ends only. A layer of constant thickness has no knots, so
only its two ends are read. Where the host is narrower between them the stagger is not tightened, without a warning.

**Effect on results.** The plies are too narrow there and `min_width` is not kept. No known stored result is affected, as for [PB-017](#pb-017).

**Evidence.** The script in #135, numbers made up. On a cap with a waist, six plies of a constant layer leave the narrowest 0.038 m at the waist, for a `min_width` of
0.08 m. `PlyStack.extents` gives the same plies 0.102 m.

**Why the tests missed it.** The blade in them tapers one way, so its narrowest place is an end of the layer.

**Similar code.** `PlyStack.extents` reads the blade's stations and the midpoints between drops too, as R4 says.

**Root cause.** The samples were the grid of the ply count, which knows nothing of the blade.

**Fix.** The samples of `PlyStack.extents` are added to the layer's own knots (`_samples` in `drops.py`, used by both). **Layups move** only
with a `rule` and `geo=`, where the ramp does not fit at a sample that is new. `WholePlies.ramps` has more rows.

**Verification.** `tests/test_drops.py`: `test_whole_plies_tighten_where_the_host_narrows_between_a_layers_ends`, which fails before the fix and is
the check that now catches it. Kind of evidence: numerics, the same plies through `PlyStack.extents` ($10^{-12}$ relative, for round-off) and the rule's
minimum width.

(pb-019)=
## PB-019 · A drop rule ramps the plies at a joint between two hosts that they run across

**Affected versions.** 0.2.0, 0.3.0 and main, with a `rule`. Issue [#136](https://github.com/samhughes-fea/plybook/issues/136).

**Symptom.** A stack given on several hosts that meet, such as a skin on the panels and the caps, is staggered on each host
on its own. The plies step back from both edges of every host, also where they run on into the next one. There is no
warning about it.

**Effect on results.** Only the widest ply is left at each joint. No known stored result is affected, as for [PB-017](#pb-017).

**Evidence.** The script in #136, numbers made up. A skin of four plies round the whole section with `DropRule(20.0)` keeps 83 % of its material at one section.

**Why the tests missed it.** Every test with a rule has one host.

**Similar code.** `whole_ply_extents` does the same to each layer that covers more than one host.

**Fix.** Not made yet. Since #143 the functions that make the extents warn where it happens, if the blade is given. A fix has to ramp
only the edges where the plies end, and share the width of a narrow band out over all the hosts it runs across. It
changes layups, so it needs the maintainer's choice.

**Check that will catch it.** `tests/test_drops.py`: `test_plies_ramped_at_a_joint_they_run_across_are_named` checks the warning. A check of the
plies' width at a joint comes with the fix.

(pb-020)=
## PB-020 · A stagger leaves the host's edge bare where the plies on the widest side stop first

**Affected versions.** 0.2.0, 0.3.0 and main, with a `rule`. Issue [#137](https://github.com/samhughes-fea/plybook/issues/137).

**Symptom.** A ply's step is fixed at the middle of its window (R4.4), which holds only where the plies on its widest side run past it.
With `widest="inside"` every `PlyGroup` that drops plies breaks this, and so does an outer group that stops before an inner one. Past the
drops the plies left keep their inset. R4 has it as a limit, but nothing warns.

**Effect on results.** The plies left are too narrow, by up to the ramp of those that stopped. No known stored result is affected, as for
[PB-017](#pb-017).

**Evidence.** The script in #137, numbers made up. Ten plies dropping to four with `widest="inside"`: at the end the four stop 0.06, 0.08, 0.10 and 0.12 m short of the
edge, where the first should reach it.

**Why the tests missed it.** `widest="inside"` is tested on a group without drops only.

**Similar code.** The plies of one windIO layer always end inner first with the outside widest, so `whole_ply_extents` has it only with
`widest="inside"`.

**Fix.** Not made yet. Since #143 the functions that make the extents warn, with the spans, and `Stagger.short` lists them. A fix has to
move the plies left out to the edge past each drop, which changes layups, or refuse such a schedule. It needs the
maintainer's choice.

**Check that will catch it.** `tests/test_drops.py`: `test_plies_left_narrow_after_the_widest_ones_stop_are_named` checks the
warning.

(pb-021)=
## PB-021 · A book ply named like a numbered layer key takes another ply's place

**Affected versions.** 0.1.0, 0.2.0, 0.3.0, and main until #142. Issue [#138](https://github.com/samhughes-fea/plybook/issues/138).

**Symptom.** A stack numbers its plies `<ply>#<n>`. In a book that also defines a ply named `uc#2`, the second ply of a `uc` group is
bound to that definition, with no error. `ply_table` fails with an unclear `KeyError` for a ply whose own name ends in `#<n>`.

**Effect on results.** The wrong material, angle and density in every laminate with that key. It needs a book with both names. No known stored
result is affected.

**Evidence.** The script in #138, numbers made up. Three carbon plies at 0° come out with a glass ply at 45° in the middle.

**Why the tests missed it.** No test has a ply name with the separator in it.

**Similar code.** The side of the blade in a windIO key (`<layer>@suction`) can not collide: a book refuses two plies of one name.

**Fix.** The number of a ply is refused where the key it makes is the name of another ply in the book, naming both (`PlyStack.rows`
and `whole_ply_extents`). A book may still hold both names: a layer kept whole, `per_ply=False`, makes no numbered key. `ply_table` reads
a ply's own name first, as the book does.

**Verification.** `tests/test_groups.py`: `test_a_ply_named_like_a_numbered_key_is_not_taken_for_it`; `tests/test_report.py`:
`test_a_ply_whose_own_name_ends_in_a_number_has_its_row`. Both fail before the fix, and are the checks that now catch it. Kind of
evidence: equations, exact keys.

(pb-022)=
## PB-022 · `book_from_materials` ignores an angle given for a name that is not in the book

**Affected versions.** 0.1.0, 0.2.0, 0.3.0, and main until #142. Issue [#139](https://github.com/samhughes-fea/plybook/issues/139).

**Symptom.** An angle under a name that is not among the cards is dropped, and the ply lies at 0°. There is no error.

**Effect on results.** The ply's angle is wrong, for a caller that misspells a name. No known stored result is affected.

**Evidence.** The script in #139, numbers made up. An angle of 45° given for `T300-5208` leaves the ply `T300/5208` at 0°.

**Why the tests missed it.** They give angles for names that exist.

**Similar code.** `book_from_windio(cards=, non_structural=)` ignores names that the file does not have too. That is left as it is: a caller may
pass one list for many blades.

**Fix.** `book_from_materials` raises a `KeyError` that names the unknown angles and the cards.

**Verification.** `tests/test_book.py`: `test_an_angle_for_an_unknown_card_is_refused`, which fails before the fix and is the check that
now catches it. Kind of evidence: equations.

(pb-023)=
## PB-023 · The ply table and the areal mass take a negative or NaN thickness

**Affected versions.** 0.1.0 (`mass_per_area`), 0.2.0, 0.3.0, and main until #142. Issue [#140](https://github.com/samhughes-fea/plybook/issues/140).

**Symptom.** `PlyBook.mass_per_area` and `ply_table` take a negative thickness off the mass, and `ply_table` leaves a NaN out of the
thinnest and thickest share. There is no error.

**Effect on results.** Only a caller that passes such a thickness; the kernel does not report one. No known stored result is affected.

**Evidence.** The script in #140, numbers made up. Layers of 2 mm and −1 mm have the mass of 1 mm.

**Why the tests missed it.** They test bad areas and lengths, not bad thicknesses.

**Similar code.** `PlyBook.laminate` refuses both. `ply_count` refuses them too, as not a whole number of plies.

**Fix.** Both raise a `ValueError` naming the layer. A thickness of zero is still taken.

**Verification.** `tests/test_book.py`: `test_areal_mass_refuses_a_negative_or_non_finite_thickness`; `tests/test_report.py`:
`test_bad_tables_are_refused`, with two new cases. They fail before the fix and are the checks that now catch it. Kind of evidence:
equations.
