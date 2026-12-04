# U0 · Installation

plybook needs Python 3.11 or later, NumPy and laminate-constitutive-model.

```bash
pip install "laminate-constitutive-model @ git+https://github.com/samhughes-fea/laminate-constitutive-model@v0.5.0"
pip install "plybook @ git+https://github.com/samhughes-fea/plybook"
```

For development, with the tests and the documentation tools:

```bash
git clone https://github.com/samhughes-fea/plybook
cd plybook
pip install -e ".[dev,docs]"
pytest -q
```
