<!-- guidelines:start (shared development standard 0.2.1; edit it there, not here) -->
## Shared rules

These rules hold in every tool repository. The full standard, with the reason
for each rule, is in the [development guidelines](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards). The rules under
"Hard rules" below this block are this repository's own.

1. **Read before changing.** `AGENTS.md`, `SCOPE.md`, then the plan doc, if the
   repository has one (its `AGENTS.md` names it).
2. **Work through pull requests.** `main` is protected. One concern per pull
   request; the title is a Conventional Commit ([commits](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/commits.md)) and
   becomes the squash commit.
3. **Keep the plan doc current.** Update its status in the same pull request as
   the work, so anyone can resume from the repository alone.
4. **No private data.** Never commit confidential inputs; never name a private
   project ([data-and-security](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/data-and-security.md)).
5. **Generic source.** `src/` and `tests/` never name or special-case a downstream
   project.
6. **Deprecate before removing** ([api-stability](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/api-stability.md)).
7. **Golden numbers move only on purpose**, with the `golden-change` label and the
   reason in the changelog ([testing](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/testing.md#golden-numbers)).
8. **Never remove `needs-decision`.** Only the maintainer settles a decision.
   Record a lasting one in `docs/decisions/`.
9. **Releases follow the workflow.** Agents prepare release pull requests; merging
   one is the release ([releasing](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/releasing.md)). Never push or move a tag.
10. **Label everything**: one type, its areas, any flag, using only labels
    that exist; never create one ([labels](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/labels.md)).
11. **Example figures are committed** and embedded in the example README; commit a
    regenerated PNG only when the example's subject changed
    ([documentation](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/documentation.md#figures)).
12. **Re-run only what failed.** After a failing check, re-run that check while
    fixing it; run everything again before asking for review.
13. **Commit as the owner.** Set git's author to the repository owner and add no
    co-author trailer, session link or generated-by line
    ([commits](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/commits.md#authorship)).
14. **Log a bug when you find it.** Before fixing a defect, add its entry to the
    D manual's bug log: next ID, status **Open**, symptom, evidence, issue. The
    fixing pull request carries the `bug` label, adds a test that fails before
    the fix, and moves the entry to **Fixed** with its verification and PR; the
    `conventional / bug-log` check fails a `bug` pull request that leaves the
    bug log unchanged ([documentation](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/documentation.md#bug-and-feature-logs)).
15. **Open an issue first.** Every pull request answers an issue: open it (with
    the issue form) before the work if none exists, and put `Closes #N`, or
    `Refs #N` for part of the work, in the pull request body. The
    `conventional / issue` check fails a body that links no issue; only
    Dependabot's and the sync's pull requests are exempt
    ([workflow](https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/workflow.md#1-issue)).

This repository's plan doc is `docs/plan.md`.
<!-- guidelines:end -->

Read this before changing the repository. It applies to people and to coding
agents alike. [SCOPE.md](SCOPE.md) says what belongs here;
[CONTRIBUTING.md](CONTRIBUTING.md) lists the checks.

## Hard rules

These are this repository's own rules, numbered on from the shared ones above.

16. **Plies, not places.** plybook says which plies exist, what each is made of
    and in what order. Where a ply lies on the blade, in metres, is placed by
    implicit-geometry-kernel from the extents plybook hands it
    ([decision 0001](docs/decisions/0001-ply-book-not-band-shapes.md)). plybook never
    builds a section, a loft or a mesh of its own.
17. **No constitutive code.** Ply and laminate behaviour (Q, ABD, failure) is
    laminate-constitutive-model's; plybook builds its `Laminate` objects and
    never computes a stiffness.
18. **Imports point down.** `src/` may import NumPy, the standard library,
    laminate-constitutive-model and implicit-geometry-kernel, nothing else from the
    suite. shell-fem, anisotropic-section-model and 1d-fem take plybook's laminates
    through the laminate maps and callbacks they already accept, so they never
    import plybook. `tests/test_import_boundary.py` checks every import.
19. **Release before the consumers.** The orchestrator pins this package by tag, so
    a change it needs is released here first ([RELEASING.md](RELEASING.md)).
