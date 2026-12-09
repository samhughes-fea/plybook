# Releasing

The rules are the shared standard's
[releasing](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/releasing.md) and
[versioning](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/versioning.md): a release is a pull request
titled `chore(release): prepare X.Y.Z`, and the synced `release.yml` tags and
releases its squash commit when it merges. Never push or move a tag by hand.

This repository's specifics:

- `__version__` lives in `src/plybook/__init__.py`; `pyproject.toml` reads it
  from there.
- The release PR moves the `## [Unreleased]` notes in `CHANGELOG.md` under
  `## [X.Y.Z] - YYYY-MM-DD`, and sets `version` and `date-released` in
  `CITATION.cff`.
- plybook needs laminate-constitutive-model and implicit-geometry-kernel by tag (the
  pins are in `requirements/suite.txt`), so a change it needs there is released there
  first. The tools and
  the orchestrator that use plybook pin it by tag, so release here before them.
- PyPI: not published.
