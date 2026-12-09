# U0 · Installation

plybook needs Python 3.11 or later, NumPy, laminate-constitutive-model and
implicit-geometry-kernel. Neither suite package is on PyPI, so install them by tag first.

```bash
pip install "laminate-constitutive-model @ git+https://github.com/samhughes-fea/laminate-constitutive-model@v0.5.0"
pip install "implicit-geometry-kernel @ git+https://github.com/samhughes-fea/implicit-geometry-kernel@v0.9.9" shapely
pip install "plybook @ git+https://github.com/samhughes-fea/plybook"
```

For development, with the tests and the documentation tools:

```bash
git clone https://github.com/samhughes-fea/plybook
cd plybook
pip install -r requirements/suite.txt
pip install -e ".[dev,docs]"
pytest -q
```
