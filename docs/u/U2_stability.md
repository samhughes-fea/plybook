# U2 · Stability and deprecation

## What is public

The public API is the names in `plybook.__all__`, which the package's `__init__.py`
imports and the [API reference](../api/index.md) documents. A module path such as
`plybook.groups` and any name that starts with an underscore are internal and may
change without notice. Import from the package:

```python
from plybook import PlyBook, PlyStack
```

## Versions and deprecation

plybook is before 1.0. A public name is deprecated for at least one release, with a
`DeprecationWarning` that names its replacement and the release that removes it,
before it is removed; a removal is listed under **Removed** in the changelog. The
shared rules are in
[API stability](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/api-stability.md)
and [versioning](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/versioning.md).

## Currently deprecated

| Name | Use instead | Removed in |
|---|---|---|
| None at present | | |

A row stays until the release in "Removed in" removes the name.
