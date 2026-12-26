# Architecture

How plybook is put together: what each module does, how a ply book becomes the
laminates of a blade, and the rules that keep its imports pointing down. Scope (what
belongs here at all) is in
[SCOPE.md](https://github.com/samhughes-fea/plybook/blob/main/SCOPE.md); the reasons
behind the big choices are in [docs/decisions/](docs/decisions/README.md).

## Data flow

```mermaid
flowchart LR
    C[material cards<br/>from the caller] --> B[PlyBook<br/>named plies: material, angle, role]
    B --> S[PlyStack<br/>ply groups and drop schedules]
    S -->|extents| K[geometry kernel<br/>places the layers]
    K -->|layer keys and thicknesses<br/>per element or wall| B
    B -->|laminate| L[laminate-constitutive-model<br/>Laminate]
```

1. **Book.** The caller hands in material cards (already loaded; plybook reads no
   database). `book_from_materials` or `PlyBook(...)` names each ply with its card,
   its fibre angle (a constant or an `AngleLaw` of span) and whether it carries load.
2. **Stack.** `PlyGroup` is plies of one book ply that drop one at a time along the
   span; `PlyStack` orders the groups, inside first. `PlyStack.extents` turns the stack
   into the kernel's `LayerExtent` objects, one per ply, keyed `"<ply>#<n>"`
   (`layer_key`), and `drop_stations` gives the span positions where the kernel puts a
   mesh station. With a `DropRule` the plies are also staggered across the wall: each
   ply's edges go to the kernel as `Inset`s in metres from the host's edges, tightened
   where the host (its width read from the kernel's `host_width`) is too narrow.
3. **Place.** The kernel places the extents on its sections and mesh and reports, per
   element or wall, the ordered layer keys and thicknesses. That geometry is the
   kernel's, not plybook's ([0001](docs/decisions/0001-ply-book-not-band-shapes.md)).
4. **Bind.** `PlyBook.laminate(keys, thicknesses, z)` reads each key back as its ply
   (`ply_name`) and builds a laminate-constitutive-model `Laminate`, kernel order as
   laminate order, with the laminate's `x` on the kernel's `e1`.

## Modules

| Module | Role | Depends on |
|--------|------|------------|
| `book` | `PlyDefinition`, `PlyBook`, `AngleLaw`, `book_from_materials`; the laminate of an element, ply counts, mass per area. | laminate-constitutive-model |
| `groups` | `PlyGroup`, `PlyStack`, `PlyRow`, layer keys (`layer_key`, `ply_name`, `KEY_SEPARATOR`), `drop_stations`, extents for the kernel. | `book`, `drops`; the geometry kernel inside `PlyStack.extents` only |
| `drops` | `DropRule`, `Stagger` (each ply's step and the stagger along the span), `stagger_report`, `span_drop_report`, `staggered_t_range`. | the geometry kernel inside `staggered_t_range` only |
| `design` | `DesignVariable`, `DesignMap` (`LayupRate`, `StationRate`): the rate of each layer and drop station with respect to a ply group's start, end, drop spacing, angle and size; `round_to_whole_plies`. | `book`, `groups`, `drops`; the geometry kernel inside one method only |

The package's `__init__.py` re-exports every public name (its `__all__`); import from
`plybook`, not from a module.

## Layering rules

- Inside the package, `design` imports `book`, `groups` and `drops`; `groups` imports `book` and `drops`; `book` and `drops` import nothing of plybook.
- Across the suite, plybook may import NumPy, the standard library,
  laminate-constitutive-model and the geometry kernel. It never imports shell-fem,
  anisotropic-section-model, 1d-fem, bem or rotor-dynamics: they take its laminates
  through the maps and callbacks they already accept.
  `tests/test_import_boundary.py` checks every import, including ones inside
  functions.
- The geometry kernel is imported lazily, inside `PlyStack.extents` and `drops.staggered_t_range`, so building a
  book and binding laminates need no kernel at import time.
- plybook holds no blade or material data and opens no database: the caller passes
  the data in.

## Where to look

| To change | Start in |
|-----------|----------|
| What a ply is, its angle law | `book.py`, `PlyDefinition` |
| Element or wall laminates | `book.py`, `PlyBook.laminate` |
| Drop schedules and layer keys | `groups.py`, `PlyGroup` and `PlyStack` |
| What the kernel receives | `groups.py`, `PlyStack.extents` |
| How a design variable moves layers and stations | `design.py`, `DesignMap` |
| Stagger across the wall, ramp ratio, minimum width | `drops.py`, `DropRule` and `Stagger` |
