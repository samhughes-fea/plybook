# Decisions

Short records of choices the maintainer has made for this repository, so they are
not reopened by accident. Each says what was decided, why, and what follows. To
change one, add a record that supersedes it; do not edit history. Decisions shared
by every repository are in the
[development guidelines](https://github.com/samhughes-fea/repository-guidelines/blob/main/decisions/README.md).

| No. | Decision | Date |
|-----|----------|------|
| [0001](0001-ply-book-not-band-shapes.md) | plybook owns the ply book; the kernel places the bands | 2026-12-04 |
| [0002](0002-golden-stacks-as-committed-fixtures.md) | P4's golden stacks are committed fixtures exported from the orchestrator (superseded by 0003) | 2026-12-09 |
| [0003](0003-public-blade-checks-opt-in.md) | Public-blade checks are opt-in and commit nothing; the stack comparison is the orchestrator's (supersedes 0002) | 2026-12-09 |
| [0004](0004-generalised-section-model.md) | How the ply book serves the generalised section model: angle rules evaluated by the kernel, drops named by drop stations, per-segment laminates in the solid engine, the design-variable map here, non-monoclinic plies refused (choice 4 superseded in part by 0005) | 2026-12-12 |
| [0005](0005-ply-book-sets-thickness.md) | The ply book sets every layer's thickness: windIO layers become whole plies, parametric layups are ply groups, and a group's size is a design variable (supersedes 0004's choice 4) | 2026-12-12 |

```{toctree}
:hidden:
:glob:

0*
```
