# U4 · Reading the ply-drop ramp

A `DropRule` asks for a ramp: `ramp_ratio=20` tapers the laminate 1 in 20 where plies stop. On a
narrow host that ramp may not fit. plybook then moves the ply edges closer together, so that the
plies still fit, and the ramp is **steeper than you asked for**
([R4](../r/R4_ply_groups_and_drop_rules.md), section 3.2).

A steeper ramp raises the stresses between the plies at the drops. Whether that is acceptable is for
your analysis or your design rules to say. plybook does not judge it.

## The warning

`PlyStack.extents` and `whole_ply_extents` give one `UserWarning` for each host whose ramp is
steeper than asked for, at the steepest place:

```text
UserWarning: the ply drops on 'cap' are steeper than asked for: the ramp is 1:7.7 at z = 8 m,
where the host is 0.0708 m wide, not 1:20. PlyStack.ramp_report lists the ramp along the span.
```

The ramp can only be checked against the host's width, so give the blade as `geo=`. Without it the
stagger is never tightened, and a ply can run off a host that is too narrow.

To stop on a steep ramp, turn the warning into an error with
`warnings.filterwarnings("error", message="the ply drops")`.

## The report

`PlyStack.ramp_report` takes the same arguments as `extents`. `whole_ply_extents` returns the same
rows as `.ramps`, with the layer's name.

```python
rule = DropRule(ramp_ratio=20.0)
extents = stack.extents(book, ["cap"], rule=rule, geo=blade)
for row in stack.ramp_report(book, ["cap"], rule=rule, geo=blade):
    if row.steeper:
        print(f"{row.host} at {row.z:.2f} m: 1:{row.effective_ratio:.1f} on {row.width:.3f} m")
```

The rows are at the span samples of the extents: where plies start and stop, midway between those
places, and at the blade's stations. Pass `zs=` to choose others, to both calls. Samples where no ply
stops short of the edge are left out.

## Making the ramp gentler

- Stop fewer plies on the narrow part, or stop them before it.
- Ramp one edge only (`edges="start"` or `"end"`) if the other can be flush.
- Lower `min_width`, if the narrowest ply may be narrower.

`plies_per_step=2` makes fewer, taller steps. The report gives the ramp over a whole step.

## Limits

- The report covers the ramp across the host. Drops too close together along the span are listed by
  `span_drop_report`.
- Between the samples the ply edges run straight, so the ramp there can differ a little.
- Where several plies stop at one station, a ply can still be left too narrow. That is
  [PB-005](../d/D6_bug_log.md#pb-005), which is open.
