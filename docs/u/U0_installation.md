# U0 · Installation

plybook needs Python 3.11 or later, NumPy, laminate-constitutive-model
(0.10.0 or later: general ply stiffnesses and the full expansion tensor) and
implicit-geometry-kernel (0.9.12 or later: `PlyStack.extents` and the drop rules build
the kernel's layer extents and metric edges). Neither suite package is on PyPI yet, so
install them from their tags first. The kernel loads the system GEOS library
(`apt install libgeos-dev`).

```bash
pip install "laminate-constitutive-model @ git+https://github.com/samhughes-fea/laminate-constitutive-model@v0.12.0"
pip install "implicit-geometry-kernel @ git+https://github.com/samhughes-fea/implicit-geometry-kernel@v0.9.17" shapely
pip install "plybook @ git+https://github.com/samhughes-fea/plybook"
```

The `geometry` extra of 0.1.0 still exists and now asks for nothing beyond the
required dependencies.

For development, with the tests and the documentation tools:

```bash
git clone https://github.com/samhughes-fea/plybook
cd plybook
pip install -r requirements/suite.txt
pip install -e ".[dev,docs]"
pytest -q
```
