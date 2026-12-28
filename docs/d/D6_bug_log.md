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
| [PB-003](#pb-003) | ply book | `layer_rates(on=[cap])` leaves out the elements on the cap's pieces | Open | – | – |

Areas: `PB` the ply book and its tables, `DC` documentation, `PK` packaging and releases.

No defect had been logged when the page was added (2026-12-05).

The first three share a cause. Where a web's foot falls inside a spar cap, the geometry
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
The orchestrator: no stored result affected (read from its code, not rerun).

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
