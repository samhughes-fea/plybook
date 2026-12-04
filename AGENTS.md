<!-- guidelines:start (shared development standard 0.2.1; edit it there, not here) -->
## Shared rules

These rules hold in every tool repository. The full standard, with the reason
for each rule, is in the [development guidelines](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards). The rules under
"Hard rules" below this block are this repository's own.

1. **Read before changing.** This file, then `SCOPE.md`.
2. **Work through pull requests.** `main` is protected. One concern per pull
   request; the title is a Conventional Commit
   ([commits](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/commits.md)) and becomes the squash commit.
3. **Keep the plan doc current** in the same pull request as the work.
4. **No private data.** Never commit confidential inputs or name a private
   project ([data and security](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/data-and-security.md)).
5. **Generic source.** `src/` and `tests/` never name or special-case a
   downstream project.
6. **Deprecate before removing** ([API stability](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/api-stability.md)).
7. **Golden numbers move only on purpose**, with the `golden-change` label and
   the reason in the changelog.
8. **Never remove `needs-decision`**; record a lasting decision in `docs/decisions/`.
9. **Releases follow the workflow.** Prepare the release pull request; never push
   or move a tag ([releasing](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/releasing.md)).
10. **Label everything**: one type, its areas, any flag
    ([labels](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/labels.md)).
11. **Example figures are committed** and embedded in the example README; commit a
    regenerated PNG only when the example's subject changed.
12. **Re-run only what failed** while fixing a failing check.
<!-- guidelines:end -->

Read this before changing the repository. It applies to people and to coding
agents alike. [SCOPE.md](SCOPE.md) says what belongs here;
[CONTRIBUTING.md](CONTRIBUTING.md) lists the checks.

## Hard rules

These are this repository's own rules, numbered on from the shared ones above.

13. **Plies, not places.** plybook says which plies exist, what each is made of
    and in what order. Where a ply lies on the blade, in metres, is placed by
    implicit-geometry-kernel from the extents plybook hands it
    ([decision 0001](docs/decisions/0001-ply-book-not-band-shapes.md)). plybook never
    builds a section, a loft or a mesh of its own.
14. **No constitutive code.** Ply and laminate behaviour (Q, ABD, failure) is
    laminate-constitutive-model's; plybook builds its `Laminate` objects and
    never computes a stiffness.
15. **Imports point down.** `src/` may import NumPy, the standard library,
    laminate-constitutive-model and implicit-geometry-kernel, nothing else from the
    suite. shell-fem, anisotropic-section-model and 1d-fem take plybook's laminates
    through the laminate maps and callbacks they already accept, so they never
    import plybook. `tests/test_import_boundary.py` checks every import.
16. **Release before the consumers.** tidalshell pins this package, so a change it
    needs is released here first.
