# U0 · Installation

plybook needs Python 3.11 or later, NumPy and laminate-constitutive-model.

```bash
pip install "laminate-constitutive-model @ git+https://github.com/samhughes-fea/laminate-constitutive-model@v0.5.0"
pip install "plybook @ git+https://github.com/samhughes-fea/plybook"
```

Ply extents and drop edges in metres (`PlyStack.extents`, the drop rules' `Inset`
edges) are geometry kernel objects, so those calls also need
implicit-geometry-kernel: the `geometry` extra. The kernel is not on PyPI yet, so
install it from the pin in `requirements/geometry.txt` (it loads the system GEOS
library, `apt install libgeos-dev`):

```bash
pip install -r requirements/geometry.txt
```

For development, with the tests and the documentation tools:

```bash
git clone https://github.com/samhughes-fea/plybook
cd plybook
pip install -e ".[dev,docs]"
pytest -q
```
