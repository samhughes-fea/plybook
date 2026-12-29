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
| [PB-004](#pb-004) | ply book | `layer_rates` judges a moving edge by the width of the cap's piece, not the cap | Open | – | – |

Areas: `PB` the ply book and its tables, `DC` documentation, `PK` packaging and releases.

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

**Why the tests missed it.** The test of `on=` uses hosts with whole names, and the kernel release
CI installs (0.9.18) does not report pieces.

**Similar code.** `on=` is the only place that compares host names. The width of a piece's host is
PB-004.

**Check that will catch it.** None yet. It comes with the fix: the rates with `on=` on a cut through a
split cap.

**Planned fix.** With the rest of plan step P10: a region's name takes in its pieces.

(pb-004)=
## PB-004 · `layer_rates` judges a moving edge by the width of the cap's piece, not the cap

**Affected versions.** Main only, since #77 (`0cdf1db`), with a map made with `geo=` and kernel
0.9.19 or later, whose layer reports name the pieces.
Issue [#76](https://github.com/samhughes-fea/plybook/issues/76).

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

**Check that will catch it.** None yet. It comes with the fix: the same layer refused, or given its
full rate, on the cap and on its pieces.

**Planned fix.** With the rest of plan step P10: take the width of the region the piece belongs to.
