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

## The ply table

`ply_table(book, layers, thicknesses, areas)` reads the same keys back: one row per
layer key with its book ply, material, the number of elements it lies in, its
thinnest and thickest share, and, given each element's area, its area, volume and
mass. Pass a mesh's `layers` and `layer_thicknesses`, or a cut's
`CutLayerAssignment.layers` and `layer_thicknesses` with segment areas.
