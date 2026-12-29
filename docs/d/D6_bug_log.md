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
| [PB-001](#pb-001) | ply book | A stagger is not tightened where a web splits the spar cap | Open | – | – |
| [PB-002](#pb-002) | ply book | `layer_rates` loses a moving edge's rate where the kernel rounds the layer's share | Open | – | – |
| [PB-003](#pb-003) | ply book | `layer_rates(on=[cap])` leaves out the elements on the cap's pieces | Open | – | – |
| [PB-006](#pb-006) | ply book | Two layers of one material in a wall are rounded to whole plies one by one | Fixed | #100 | Unreleased |
| [PB-007](#pb-007) | ply book | `round_to_whole_plies` rounds groups of one ply one by one | Open | – | – |
| [PB-008](#pb-008) | ply book | `WholePlyRow.vanishes` misses a layer that tapers straight to nothing | Fixed | #102 | Unreleased |

Areas: `PB` the ply book and its tables, `DC` documentation, `PK` packaging and releases.

No defect had been logged when the page was added (2026-12-05).

The first three share a cause. Where a web's foot falls inside a spar cap, the geometry
kernel splits the cap into pieces named `<cap>:<piece>`, and plybook reads the cap as one host.

(pb-001)=
## PB-001 · A stagger is not tightened where a web splits the spar cap

**Affected versions.** 0.2.0, 0.3.0 and main, for `PlyStack.extents(rule=, geo=)`; 0.3.0 and
main for `whole_ply_extents` with `rule=` and `geo=`. 0.1.0 has no `geo=`.
Issue [#88](https://github.com/samhughes-fea/plybook/issues/88).

**Symptom.** The kernel's `blade.host_width` gives NaN for the cap where it is in pieces.
`Stagger.stagger` takes `min(s, max(room, 0))`, which returns the full ramp `s` when the room is
NaN. The ply edges are then set too far in, with no error or warning.

**Effect on results.** The plies are too narrow in every tool that takes the extents. It needs a
span sample of the stagger where the cap is split and a ramp that does not fit there. The law
is linear between samples, so the error reaches the samples on either side.

**Evidence.** Kernel gallery layout `2C-F-PA-0R`, cap `spar_cap_suction_surface_0`, split at
$z = 8.0$ m with 0.071 m over both pieces; six plies of 1 mm, three to 9 m and three to 8 m,
`DropRule(20.0)`. The innermost ply is inset 0.100 m from each edge at 8.0 m; R4's tightened
stagger gives 0.038 m. Without a blade:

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

**Way round it.** Pass `zs=` with no sample where the cap is split.

**Planned fix.** The width of a region is the sum over its pieces, and a width that is still NaN
raises an error.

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

**Planned fix.** With the rest of plan step P10: read the kernel's `layer_share_rates` and its
`rounded` flag, not the share.

(pb-003)=
## PB-003 · `layer_rates(on=[cap])` leaves out the elements on the cap's pieces

**Affected versions.** Main only, since #77 (`0cdf1db`), with kernel 0.9.19 or later, whose layer
reports reach the pieces. Issue [#76](https://github.com/samhughes-fea/plybook/issues/76).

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

**Planned fix.** With the rest of plan step P10: a region's name takes in its pieces.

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

**Affected versions.** Main only, since #77 (`0cdf1db`). No release has `round_to_whole_plies`.
Issue [#98](https://github.com/samhughes-fea/plybook/issues/98).

**Symptom.** As PB-006, for a design: two groups of one ply in a stack are each rounded on their own.

**Effect on results.** The rounded stack can be one ply too thick or too thin. No default result
uses it.

**Evidence.** A stack of a 1.5 mm face, a core and a 1.5 mm face, in 1 mm plies, is rounded to two
plies a face: 4 mm for 3 mm. The script is on the issue.

**Why the tests missed it.** They round stacks with one group of each ply.

**Similar code.** Found by the search for code similar to PB-006.

**Check that will catch it.** None yet. It comes with the fix: the plies of a stack against the
nearest whole number of the design's total.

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
