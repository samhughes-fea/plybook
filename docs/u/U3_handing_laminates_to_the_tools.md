# U3 · Handing laminates to the tools

plybook never imports the tools that use its laminates, and they never import
plybook. Each tool takes a callable with the same shape as `PlyBook.laminate`:

```python
laminate_for(keys, thicknesses, z)  # -> laminate_constitutive_model.Laminate
```

`keys` and `thicknesses` are one element's (or wall segment's) layers as the geometry
kernel places them, innermost first; `z` is the span position, at the element's
centroid. The orchestrator builds the book and the layer extents, and passes
`book.laminate` (or a small function around it that maps the kernel's wall labels to
book plies) to each tool.

| Tool | Call | What it does with the laminate |
|---|---|---|
| shell-fem | `BladeBuilder.from_shell_mesh(mesh, geo).build_layered(book.laminate, kinematics)` | one laminate per shell element, offset by the mesh eccentricity |
| anisotropic-section-model | `ThinWalledSection.from_layered_cut(jet.cut, jet.layer_assignment(extents), book.laminate)`, with `jet = blade.probe(field, s)` the kernel's section jet | one laminate per wall segment; skins and caps keep their outer face on the outer mould line |
| 1d-fem | `blade_beam_job(..., breaks=drop_stations(stacks, z0, z1))` | a beam node at every ply drop, so no element straddles a change of laminate |

The mesh must carry the extents: `apply_layer_extents(shell_mesh(geo, h=..., sub_partitions=extents), geo, extents)`.
A segment or element no extent reaches keeps the kernel's wall labels, so a book
that covers only some plies needs a fallback for those labels.

A windIO layer whose fibres are off 0° and 90° has two plies in the book, one for each side of the blade, because windIO
turns a positive angle towards the leading edge on both ([R3](../r/R3_windio_book.md)). Pass the kernel's extents through
`key_by_surface(extents, book)` before they reach the mesh. `whole_ply_extents` does it itself.

When a ply carries a fibre rule (`PlyDefinition(fibre=)`), the kernel gives each
layer's angle beside its key: `ShellMesh.layer_angles` for elements and, from kernel
0.9.18, `CutLayerAssignment.layer_angles` for wall segments. Pass one element's or
segment's row on as `book.laminate(keys, thicknesses, z, angles=row)`. A layer without
a rule has NaN there and keeps the book's angle. Two cases take no angles:

- When no extent has a rule, `layer_angles` is empty and has no rows to index: leave
  `angles` out.
- A segment or element no extent reaches has an empty row: bind its wall labels without
  `angles`.

shell-fem's `build_layered` passes the angles on. The section model's
`ThinWalledSection.from_layered_cut` does so from the release that includes its pull
request 424; its releases up to 0.23.0 do not. Its solid sections
(`SectionMesh.from_kernel(..., laminate_for=)`) do not either. Where the angles are not
passed on, a rule ply takes the book's own angle. Only the solid sections warn of it, from
the release that includes the section model's pull request 495.

A function put around `book.laminate` must take the angles and hand them on:

```python
def laminate_for(keys, thicknesses, z, angles=None):
    return book.laminate([k.split(":")[0] for k in keys], thicknesses, z, angles=angles)
```

:::{warning}
In the section model 0.22.0 and 0.23.0, a wall far shorter than the rest spoils the stiffness
of a section with `wall_bending="deformable"`, the default, and gives no warning. The kernel's
round cuts, such as a blade root, have such walls: a circle of 1 m has under 1 % of its `EA`.
Pass `wall_bending="restrained"` to `from_layered_cut`, which gives the right stiffness unless
the section has an `initial_curvature`. The release that includes the section model's pull
request 499 corrects both.
:::

:::{warning}
Where the two faces of a thin wall come to under 1.5 plies in total, `whole_ply_extents` leaves a ply on one
face only. Do not use the wall for web buckling or local bending there: its own bending
stiffness is far below the file's. `WholePlies.splits` lists these spans; look for rows whose `without_ply`
is not empty ([R5](../r/R5_whole_plies.md), section 5).
:::

:::{warning}
Do not cut a section exactly at a station where plies end. The cut then has the plies that end there as well as
those that go on or start there, with no error: where one group of plies ends and the next starts, the wall
is twice as thick. The thin-walled and the solid section both take the extra plies. Cut about 1e-6 m to the side of
the station that the section stands for. `drop_stations` lists the stations inside the span
(bug log [PB-013](../d/D6_bug_log.md#pb-013)). `PlyStack.keys_at` leaves out the plies that end at the station it is given,
so at the end of a wall, such as the blade's tip, it gives none: ask it about 1e-6 m inside the end.
:::

## The ply table

`ply_table(book, layers, thicknesses, areas)` reads the same keys back: one row per
layer key with its book ply, material, the number of elements it lies in, its
thinnest and thickest share, and, given each element's area, its area, volume and
mass. Pass a mesh's `layers` and `layer_thicknesses`, or a cut's
`CutLayerAssignment.layers` and `layer_thicknesses` with segment areas. Where a layer
covers part of an element, volume and mass count the covered share and `area` counts
the whole element.

## Design derivatives

`DesignMap(stack, book)` links a tool's ply derivatives to the parameters design moves: a
ply group's start, end, drop spacing, angle and size. For the section model at one cut:

```python
m = DesignMap(stack, book)
a = jet.layer_assignment(stack.extents(book, hosts))
section = ThinWalledSection.from_layered_cut(jet.cut, a, book.laminate)
ids = [w.laminate_id for w in section.geometry.walls]
for v in m.variables:
    dK = sum(r.rate * section_derivative(section.analysis, LayupParameter(r.laminate_id, r.ply, r.kind)).stiffness
             for r in m.layer_rates(v, a.layers, a.layer_shares, jet.cut.z, hosts=a.hosts, on=hosts, laminate_ids=ids))
```

A start, an end or a drop spacing changes no layer at a fixed cut. It moves drop stations:
`m.station_rates(v)` gives each one's rate, and a span integral gains the rate times the jump
of its integrand there.

:::{warning}
Do not chain the section model's ply-thickness derivatives for a stack on a skin or a cap yet.
There a thicker ply moves the stack's middle inward, and the section model's thickness
derivative holds the laminate's offset, so the chained stiffness derivative is wrong: by about
a quarter in one bending term of the test section ([V6](../v/V6_design_variable_map.md)). Wait
until the section model gives the derivative with respect to the offset. Size on a web, and
angle, start, end and drop spacing on any host, are not affected.

Do not chain the section model 0.23.0's derivatives of the through-thickness stress, or of
the strength from a 3D failure criterion, either: they are wrong in short walls, without a
warning (the section model's issue 500). This fault does not touch the stiffness derivatives above.
:::

A stack staggered by a `DropRule` works for the variables that move no edge across the wall;
the others wait for the geometry kernel ([R6](../r/R6_design_variable_map.md), section 6).

`round_to_whole_plies(stack, book)` turns the finished design into whole plies of the book and
reports the difference group by group.
