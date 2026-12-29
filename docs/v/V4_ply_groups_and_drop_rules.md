# V4 · Ply groups, drop schedules and the stagger

## Scope

Checks [R4](../r/R4_ply_groups_and_drop_rules.md): the drop schedule (R4.1)–(R4.3), the
stagger (R4.4)–(R4.10), the span-drop check (R4.11), and the hand-off to the geometry
kernel. That hand-off covers the extents, the mesh stations, the ply volume on the
mesh, and the drop keys in the kernel's layer reports.

## Method

1. **Closed forms.** The schedule and the stagger are evaluated on stacks small enough
   to work by hand, against (R4.1)–(R4.11).
2. **The orchestrator's implementation.** The schedule and the stagger were ported from
   the orchestrator's ply group and wall laminate. A 10-to-4-ply cap with 1 mm plies,
   ramp ratio 20, dropping over $z = 0$ to 6 m, on a narrow and a wide host whose
   half-width is linear in $z$, is compared with the stagger, insets and slopes that
   implementation gives (`tests/golden/wall_stagger.json`, synthetic inputs).
3. **The kernel.** Stacks are handed to the kernel at the pinned release. The kernel
   meshes them and places them on section cuts, and the result is checked against R4:
   - stations at the drops,
   - ply volume on the mesh against the rule's widths integrated along the span,
   - every drop key on the root side of its station and none on the tip side, in the
     mesh and in the cut layer report.

## Results

### Schedule

| Check | Result |
|---|---|
| 5 plies dropping to 2 over 0 to 6 m | ends 1.5, 3.0, 4.5, 6.0, 6.0 m, inner first (R4.1, R4.2) |
| 30 plies dropping to 6 over 0 to 12.001 m, against the orchestrator's ply group | every end equal to `pytest.approx` |
| No `n_end` | no drops; bad counts, windows and thicknesses refused |
| Layer keys | `uc#1` … numbered per book ply across groups; the book reads each as its ply |
| Drop stations of one stack and of two | (2.0, 4.0) and (1.0, 2.0, 4.0) m, interior ends only (R4.3) |

### Stagger

| Check | Result |
|---|---|
| Stagger, every inset and $R_\mathrm{eff}$ on the narrow and wide host, against the orchestrator | equal to $10^{-12}$ relative at every station |
| Narrow host | $R_\mathrm{eff} < R$ somewhere, and the report flags it |
| Two plies per step against one | nominal stagger doubles, (R4.4)–(R4.6) |
| Widest face inside against outside | the step order reverses |
| Minimum width, both edges and one edge | $(W - w_\mathrm{min}) / (2 \cdot 7)$ and $\min(s_0, W/7)$, (R4.7), (R4.8) |
| Three of six plies stop at one station 1 m before the others, (R4.12) | the room shared over 6 gaps at the station, by hand |
| 160 made-up stacks (1 to 4 groups, both faces, one and both edges, 1 or 2 plies per step) on a 70 mm host | every ply keeps more than $w_\mathrm{min}$ at every one of its stations, (R4.10) |
| A wide host | the nominal stagger $s_0$ |
| Ramp warned of and reported, against the insets in the extents | the same ramp; one warning per host, none where the ramp fits |
| Bad rules | refused |
| Three drops 0.02 m apart with a 0.03 m ramp | three rows reported (R4.11) |
| Extents with a rule | ramped ends become kernel `Inset`s; an inset that varies along the span becomes a `TableLaw` with the values of (R4.9) |

### The kernel

| Check | Result |
|---|---|
| Extents without a rule | one per ply and host, with the row's key, window and stack position |
| A stack meshed by the kernel | a mesh station at every drop station; the book binds every element's layers |
| A staggered 12-to-4-ply cap meshed by the kernel | no ply edge inside an element; partial plies spread; ply volume within $2 \times 10^{-3}$ of the rule's widths integrated along the span |
| Drop keys, unstaggered and staggered (two groups, 7 plies) | the kernel's `drop_stations` of the extents equal plybook's to $10^{-9}$ m; every stopping key on the mesh and the cut 0.05 m root-side of its station and on neither tip-side; every starting key the other way round |

## Limits

- The orchestrator comparison checks agreement between two implementations of the same
  rule. It shows the port is faithful, not that the rule makes a good laminate.
- The staggered cut check leaves out the extents whose span window misses the cut,
  because the kernel raises on those (implicit-geometry-kernel #288). For plies with
  ramped ends it therefore checks the root side of each drop, and the tip side only
  through the mesh.
- No check compares a staggered cap with a manufactured part or a published ply book.

## In CI

| Check | Tolerance in the test |
|---|---|
| Schedule, keys, drop stations | exact or `pytest.approx` default (`tests/test_groups.py`) |
| Stagger against the orchestrator | $10^{-12}$ relative (`test_the_stagger_matches_the_orchestrators_wall_laminate`) |
| Steps, widest face, minimum width, bad rules, span-drop report, insets | `pytest.approx` default (`tests/test_drops.py`) |
| Minimum width (equations: (R4.7) by hand, and the bound (R4.10) itself) | `pytest.approx` default; the bound with no tolerance, since every ply keeps a margin over it (`test_plies_that_stop_together_keep_the_minimum_width`, `test_every_ply_keeps_the_minimum_width`) |
| Ramp warning and report (equations: the inset of one step over its thickness, both by the same arithmetic) | `pytest.approx` default (`test_extents_warn_once_per_host_of_the_steepest_ramp`, `test_a_ramp_that_fits_gives_no_warning`, `test_whole_plies_report_and_warn_of_the_ramp`) |
| Ply volume on the kernel's mesh | $2 \times 10^{-3}$ relative (`test_a_staggered_cap_meshes_and_keeps_its_plies_volume`) |
| Drop keys in the kernel's reports | exact membership; stations to $10^{-9}$ m (`tests/test_drop_keys.py`) |
