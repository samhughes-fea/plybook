# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- The design-variable map (plan P10, first part; decisions 0004 choice 4 and 0005): `DesignMap(stack, book, rule=, geo=)` gives, for a ply group's start, end, drop spacing, angle and size (`DesignVariable`), the thickness and angle rate of each layer in each element or wall segment (`layer_rates`, named as the section model names its layup parameters), the rate of each drop station with the keys that start or stop there (`station_rates`), and the rate of a staggered ply's edge in metres (`inset_rate`, `Stagger.inset_rate`). A variable that moves a staggered edge through a partly covered layer is refused until the geometry kernel reports the rate of its share. `round_to_whole_plies` turns a design back into whole plies and reports the difference. `PlyGroup(drop_spacing=)` sets the spacing of a group's drops; without it they fill the window as before. R6, V6 (#77).
- The kernel's fibre angles are checked from the rule to the section stiffness: a geodesic ply on a cylinder gives the section model the section of a constant-angle ply. R1 derives the binding of these angles (R1.10), V1 lists its checks, and U3 says how a function around `book.laminate` passes `angles=` on (#85).
- U3 warns of two faults of the section model on short walls: the stiffness of round cuts in 0.22.0 and 0.23.0 (use `wall_bending="restrained"`), and the derivatives of through-thickness stress and 3D strength in 0.23.0 (#87).
- `PlyStack.extents` and `whole_ply_extents` warn, once per host, where a drop rule's ramp is steeper than asked for because the host is too narrow. `PlyStack.ramp_report` takes the arguments of `extents` and lists the ramp along the span, `WholePlies.ramps` does so for whole plies (`StaggerRow` gains `layer`), and U4 explains it. The extents do not change (#95).
- Four staggered ply schedules worked by hand check every ply's end station, inset and volume, in the extents and on the kernel's shell mesh. V4 (#106).
- An opt-in check of `whole_ply_extents` against a published ply schedule, read from a local copy of the report (NREL/CP-5000-50658). V5 says how to round a minimum thickness up: plybook rounds to the nearest whole ply (#107).
- Whole-ply rounding is checked on 200 made-up walls and 600 made-up designs: the plies hold the design's total, every ply gained or lost is reported, and the order of the layers does not change the total. R5 says how far layers whose bands overlap can be from it. R5, V5, V6 (#109).
- `key_by_surface` and `surface_key`: the side of the blade in the key of an off-axis windIO layer (#116).
- `ply_table` has its definition in R2 and hand-worked checks in V2, down to the mass of a staggered cap on the kernel's mesh (#124).
- An opt-in code-to-code check of `book_from_windio` and `whole_ply_extents` against Sandia's pyNuMAD on public blade files: every material constant, layer angle and ply count (#122).
- `PlyStack.extents` and `whole_ply_extents` warn of two things a drop rule does wrong: it ramps plies down at a joint between two hosts that they run across (seen where `geo=` is given), and it leaves plies too narrow where the ones on the widest side stop first, as in every group with drops under `widest="inside"`. `Stagger.short` lists the spans of the second. The extents do not change. Bug log PB-019 and PB-020, both still open (#143).

### Known issues

- `DesignMap.layer_rates` can lose the rate of a moving edge where the kernel rounds a layer's share. Bug log PB-002 (#89).
- A section cut exactly at a station where plies end also counts the plies that end there, so the wall can be twice as thick. U3 gives a workaround. Bug log PB-013 (#128). The kernel has chosen its rule, and `PlyStack.keys_at` follows it already except at the end of a wall, where it gives no plies; its docstring, R4 and U3 say so (#130).
- Eight faults found by a search of the source are logged, PB-016 to PB-023: three in whole-ply counts and in a stagger tightened to the blade, two in a stagger across joints or past its widest plies, and three where a wrong input gives a number instead of an error (#141).

### Changed

- The consumer tests import `FSDTModel` from laminate-constitutive-model, its home, instead of through shell-fem, which will deprecate the re-export (#81).
- Geometry kernel pin moved to v0.9.18, which gives the fibre angle of each layer on a section cut (`CutLayerAssignment.layer_angles`) for `laminate(..., angles=)`. The section model passes them on from the release that includes its #424 (#83).
- The public API is checked by the suite's shared script (guidelines decision G-0031): `tests/golden/public-api.json` records every public name in full, and a pull request that removes or changes one needs the `breaking` label. The repository's own snapshot script and test are gone (#79).

### Fixed

- `WholePlyRow.vanishes` is true for a layer that tapers straight from half a ply or more to nothing (bug log PB-008). It was false, though the layer has no ply over the last part. The plies do not change (#102).
- `round_to_whole_plies` rounds groups of one ply in a stack together, such as the two faces of a sandwich (bug log PB-007). Each was rounded on its own, so the stack could be a ply too thick or too thin. Only stacks with two or more groups of one ply move; no release has the function. R6, V6 (#101).
- A drop rule's stagger tightens to a spar cap that a web splits into pieces (`PlyStack.extents` and `whole_ply_extents` with `rule=` and `geo=`; bug log PB-001). The kernel gives no width for such a cap, and the stagger was left at the full ramp without a warning, so the plies were too narrow there. **This moves layups made by 0.2.0 and 0.3.0** where a span sample falls on such a split, or where the host is not on the blade, and the full ramp does not fit; others keep theirs. Samples where the host is absent are now left out, and a NaN width given to `Stagger` raises an error (#90).
- `DesignMap.layer_rates` on a spar cap that a web splits: `on=` takes in the cap's pieces, and a moving edge is judged by the width of the cap, not of the piece. Both lost rates without an error (bug log PB-003 and PB-004) (#94).
- A drop rule tightened to a narrow host keeps every ply at least `min_width` wide where several plies stop or start at one station (bug log PB-005). They could be left narrower, or with crossed edges, which the kernel refuses. Layups move only there: the plies get wider and the ramp steeper (#96).
- `whole_ply_extents` rounds layers of one ply that share a band of a wall together, such as the two faces of a web or the outer and inner skin (bug log PB-006). Each was rounded on its own, so the wall could be a ply too thick or too thin; it is now the nearest whole number of plies, and an odd ply between equal faces goes to the outer one. **This moves layups made by 0.3.0** where a table splits one material into two layers of a wall, by at most one ply a layer; other walls keep theirs. `WholePlies.splits` (`SplitLayerRow`) lists where a layer has a ply more or fewer for it, or none (`without_ply`): a wall of two faces under 1.5 plies in total keeps a ply on one face only, and should not be used for web buckling or local bending there. R5, V5, U3 (#100).
- Groups of one ply on a window inside a longer group's (`round_to_whole_plies`), and layers of one ply on a band under two wider ones that overlap (`whole_ply_extents`), add up to the wall's rounded total (bug log PB-009). They could be a ply or more off it. Unreleased code only; other layups do not move. R5, R6, V6 (#110).
- `book_from_windio` turns a positive windIO fibre angle towards the leading edge on both sides of the blade, as windIO defines it (bug log PB-010). On the suction side it turned it towards the trailing edge. A layer whose fibres are off 0° and 90° is now two plies, `"<layer>@suction"` and `"<layer>@pressure"`; pass the kernel's extents through `key_by_surface`, or `whole_ply_extents`, which does it itself (#116).
- `material_card` and `book_from_windio` refuse an isotropic windIO material that lists different values, and an orthotropic one with more than three (bug log PB-012). The extra values were dropped (#118).
- `PlyBook.mass_per_area` raises when its keys and thicknesses differ in number (bug log PB-011). It left out the extra layers, and the mass was too small (#117).
- `PlyStack.keys_at` takes positions within 1e-9 m as one (bug log PB-014). Where one group ended and the next started at one station but for round-off, it gave both groups, or neither. What it returns changes only within 1e-9 m of a ply's start or end; the extents do not change (#131).
- Ends of plies within 1e-9 m are one station in a tightened stagger, the span-drop report and `drop_stations` (bug log PB-015). Two groups that end at one station but for round-off could change the stagger beside it, and the report could list a pair of drops that is not there. **This moves layups made by 0.2.0 and 0.3.0** with a drop rule tightened to the blade where two ends differ by less than 1e-9 m and are not equal; others keep theirs (#131).
- Three wrong inputs raise an error instead of giving a wrong number: a numbered ply whose layer key is also the name of another ply in the book, which took that ply's material and angle (bug log PB-021); an angle given to `book_from_materials` for a name that is not among the cards, which left the ply at 0° (PB-022); and a negative or non-finite thickness given to `PlyBook.mass_per_area` or `ply_table` (PB-023). `ply_table` also takes a ply whose own name ends in `#<n>`. No other result changes (#142).
- `whole_ply_extents` and `round_to_whole_plies` round a layer of exactly half a ply over a whole number up, as documented, whatever its decimals (bug log PB-016). 0.15 mm in 0.1 mm plies gave one ply, and 1.5 mm in 1 mm plies two. **This moves layups made by 0.3.0** where a layer that shares its rounding with no other is exactly such a half: it can gain one ply there. Others keep theirs. R5 (#144).
- A drop rule tightened to the blade (`rule=` with `geo=`) uses the width of the band the plies lie on, not of the whole host (bug log PB-017), and `whole_ply_extents` reads that width at the blade's stations and midway between drops too, as `PlyStack.extents` does (PB-018). Plies could be left narrower than `min_width` without a warning, or with crossed edges, which the kernel refuses. **This moves layups made by 0.2.0 and 0.3.0** with both `rule=` and `geo=`, where the ramp does not fit the band or fits at the layer's ends only: the plies get wider and the ramp steeper. Others keep theirs. `DesignMap` takes the `t_range` of the extents (#145).

## [0.3.0] - 2026-12-26

### Added

- Plies of general materials (plan P8, decision 0004 choice 5): a `MaterialCard` with a full 6 × 6 stiffness (laminate-constitutive-model's `AnisotropicProperties3D`) binds as an orthotropic one does, and its 6-component expansion reaches the laminate from the card. `PlyDefinition` refuses a card whose stiffness or expansion is not monoclinic about the ply normal, naming the ply; until now the constitutive model refused it only when a laminate was built. The laminate-constitutive-model floor moves to 0.10.0, the first release with both, and CI installs v0.12.0 (was v0.8.0). R1, V1 (#73).
- `whole_ply_extents(per_ply=False)`: the whole plies of a windIO layer as one extent under the layer's own key, its thickness the step law `n(z) t_ply`, instead of one extent per ply. The plies and the report are the same; only the layer's own ends are drop stations. For blades whose layers have many thin plies (#70, #71).
- `PlyDefinition(fibre=)` takes a fibre rule of the geometry kernel (`structure.AlongDirection`, `structure.GeodesicFrom`; plan P9, decision 0004 choice 1, kernel decision 0051). The book does not evaluate it: `PlyStack.extents` and `whole_ply_extents` hand it to the kernel on every extent of that ply (`LayerExtent(fibre=)`), the kernel reports the angle per element (`ShellMesh.layer_angles`), and `PlyBook.laminate(..., angles=)` binds it. The ply's `angle` stays its angle wherever the kernel reports none. A ply without a rule makes the same extents as before, so kernels up to v0.9.15 still work (#62).
- `PlyBook.laminate(keys, thicknesses, z, angles=)` binds the fibre angles the geometry kernel reports for an element's layers (plan P9, decision 0004 choice 1, kernel decision 0051): one per key in radians about E's `e1`, converted to degrees; a NaN keeps the ply's own angle at `z`. Without `angles` nothing changes. shell-fem's `build_layered` passes this keyword when the kernel mesh carries `layer_angles` (#61).
- `whole_ply_extents` (plan P11, decision 0005): the kernel's windIO layer extents become one extent per whole ply of the book ply's `ply_thickness`. The count is the nearest whole number, and each ply ends where the file's thickness crosses its half-ply level, so every end is a drop station. Plies stack inside the layer's place, with the shortest innermost, and a `DropRule` can stagger them across the wall. `WholePlies.report` gives each layer's largest difference from the file (at most half a ply), the ratio of material, and the layers kept continuous or vanishing. R5 and V5 (#55).
- Plan steps P7 to P10 for the section model's generalised section, and decision 0004 with the maintainer's five choices behind them: angle rules evaluated by the kernel and passed to `laminate_for(..., angles=)`, drops named by the kernel's drop stations, per-segment laminates in the section model's solid engine, the design-variable map here, and non-monoclinic ply stiffnesses refused in `PlyDefinition`. The plan's P1, P3, P4 and P5 states are brought up to date (#41).
- R4 and V4: the derivation of the drop schedule, the stagger and the span-drop check, and their evidence. New `tests/test_drop_keys.py` checks that every drop key reaches the kernel's mesh and cut layer reports at its station and that the kernel's `drop_stations` are plybook's, with and without a drop rule (plan P7). It found implicit-geometry-kernel #288 (#45).
- Decision 0005: the ply book sets every layer's thickness. Plan step P11 turns a windIO layer's thickness into whole plies through plybook, P10 takes a ply group's size as a design variable (superseding 0004's choice 4), and P6 moves the orchestrator's parametric layups onto `PlyStack`. SCOPE.md says plybook reads the thickness of a windIO layer (#47).

### Changed

- The installation page names the kernel floor `pyproject.toml` declares (0.9.12) and installs v0.9.17, and the README's status is current (#75).
- CI: moves the shared test workflow to guidelines 2df95cc (decision G-0030, samhughes-fea/repository-guidelines#78), which carries the geometry kernel's CI speed-ups: one maths thread per pytest worker, better balanced workers, Python 3.11 before a merge and the other versions nightly, coverage on full runs only. (#68)
- Docs: the scope page's links to the decision records resolve inside the site (`:relative-docs:` on the include of `SCOPE.md`); myst-parser 5.2.1 reports them as broken links otherwise (#57).
- Docstrings and the R3, R5 and V5 pages name the kernel's windIO layer reader `blade.layer_extents_from_windio`, its name from kernel 0.9.15 (`blade.windio_layer_extents` goes in 0.9.16) (#59).
- Geometry kernel pin moved to v0.9.17, whose shell mesh takes the laminate frame E from the blade's reference axis tangent (kernel decision 0044): on a prebent or swept blade the `e1` that ply angles are measured from follows the axis; a straight blade is unchanged (#66).
- Geometry kernel pin moved to v0.9.16, which carries the fibre rule types (kernel decision 0051). The tests of `PlyDefinition(fibre=)` now run in CI; they skipped on v0.9.15 (#64).
- Geometry kernel pin moved to v0.9.15, which makes `trailing_edge="medial"` the default of `BladeGeometry` and deprecates the renamed and internal names of its API freeze (gone in 0.9.16). Every `BladeGeometry(...)` here already names its trailing edge. (#57).
- Geometry kernel pin moved to v0.9.14, which removes `section_normal_at` and `cut_layer_assignment` (nothing here calls them) (#53).
- The geometry kernel is pinned at its v0.9.13 release (`requirements/geometry.txt`; was v0.9.12). 0.9.13 adds the section jet's regions and wall-gauge rates and deprecates `section_normal_at` and `cut_layer_assignment` (removed in 0.9.14), which this package does not call. The floor is unchanged (#51).
- The consumer and drop-key tests and U3 take a cut's layers from the kernel's section jet (`blade.probe(field, s).layer_assignment(extents)`) instead of `cut_layer_assignment`, which the kernel deprecated in 0.9.13 and removes in 0.9.14. The kernel pin and floor move to v0.9.12, the first release with the jet. No API change (#49).
- CI installs the kernel at v0.9.11, which includes `blade.cut_layer_assignment` (v0.9.10) and is the release the orchestrator requires. The floor stays at 0.9.9. The test blades pass `trailing_edge="pinch"`, today's default, ahead of the kernel's change of default in 0.9.12, so no mesh or golden number moves (#43).

## [0.2.0] - 2026-12-11

### Added

- `ply_table(book, layers, thicknesses, areas=None)` (`PlyTableRow`): one row per layer key over a mesh's elements or a cut's segments, with its book ply, material, element count, thinnest and thickest share and, given areas, its area, volume and mass (plan P5). New U3 page: `PlyBook.laminate` is the `laminate_for(keys, thicknesses, z)` callable shell-fem's `build_layered` and the section model's `from_layered_cut` take, and 1d-fem's `breaks` takes `drop_stations`; `tests/test_consumers.py` runs the book through them where they are installed (#34).
- An opt-in check of the windIO book on the open blades of a blade database checkout (`tests/test_windio_reference_blades.py`, marker `private_data`; reads `REFERENCE_BLADES_DIR` or `reference_blades/`, skips without it). It checks behaviour only and commits no value from the files: every material becomes a card or is refused by name, and every layer gets a ply under its name. Decision 0003 supersedes 0002: no golden stacks are committed here, and the comparison with the orchestrator's stacks is the orchestrator's global check. Plan P4 is done (#32, #33).

- A ply book from the material and fibre-orientation half of a windIO blade (plan P4,
  first half; R3, V3). `material_card(entry)` turns a windIO material into a
  laminate-constitutive-model card: orthotropic constants in windIO's order, isotropic ones
  with the file's `G` or the isotropic relation, and strengths only when every in-plane one
  is published and positive (none is filled in). `book_from_windio(materials, layers)` makes
  one ply per layer, named as the kernel keys the layer, with its fibre angle in degrees
  (mapped along the span by `s_of_z` where it varies), its material's `ply_t`, cards passed
  in for materials the file cannot make, and mass-only plies by name.
  laminate-constitutive-model moves to `>=0.8.0` (`requirements/suite.txt` pins `v0.8.0`),
  the first release whose cards may carry no strengths (#30, #31).
- Drop rules (plan P3): `DropRule(ramp_ratio, plies_per_step, edges, widest, min_width, mesh_lines)` staggers a stack's plies across the wall. Counted from the face that keeps the widest ply, step `i` stops `ramp_ratio` times the thickness of the steps before it short of each ramped edge; where the host is too narrow the stagger tightens to `(W - min_width) / (2 (n + 1))` per step (one edge: `/ (n + 1)`), `n` the steps present made continuous between drops, so the narrowest ply keeps `min_width`. `PlyStack.extents(book, hosts, rule=, geo=, zs=)` gives each ply's edges as kernel `Inset`s in metres (tightened through the kernel's `host_width` when `geo` is given) and the rule's `mesh_lines` (`"span"` by default: stations at the drops, partial plies spread over the element their edge crosses). `Stagger`, `stagger_report` (where the slope steepens) and `span_drop_report` (neighbouring span drops closer than the ramp) report the rule. Golden numbers: the orchestrator's wall-laminate stagger on a 10-to-4-ply cap, narrow and wide, to 1e-12 (`tests/golden/wall_stagger.json`). Needs the kernel with decision 0031 (#16).
- The R and V manuals: R0 notation and bibliography, R1 binding layer keys to a
  laminate, R2 ply count and areal mass, with V1 and V2 and four tests that check the
  stack order, the angle sign, the closed-up stack and the ply-count tolerance (#9).

### Changed

- `material_card` names the missing key when a windIO material lacks one (`has no 'nu'`, `has no 'rho'`), and `rho` is checked with the other constants (#32, #33).
- implicit-geometry-kernel is a required dependency, `>=0.9.9`, the first kernel release with layer extents and metric layer edges (was: the `geometry` extra at `>=0.9.8`, which stays and now adds nothing). `requirements/geometry.txt` pins the `v0.9.9` tag (was a commit) and `requirements/suite.txt` includes it, so CI and the docs build install both suite packages from one file. The plan's P1 and P3 states are current (#25).
- The geometry kernel, which `PlyStack.extents` and the drop rules import, is now declared: the `geometry` extra, pinned once in `requirements/geometry.txt`; the constitutive model's pin moves to `requirements/suite.txt`. A test checks that every suite package `src/` imports is a declared dependency or extra (#28).
- The `slow`, `private_data` and `external` test markers of the shared testing standard are registered, with `--strict-markers`. (#8)
- Shared workflows re-pinned to guidelines 795bd94: the bug-log check also takes a bug log split into a folder of area pages (#20).

### Documentation

- Decision 0002: plan P4's golden stacks are exported once from the orchestrator and committed as JSON fixtures under `tests/golden/`, from public reference blades only, so plybook's tests read no database (#26).

## [0.1.0] - 2026-12-05

### Added

- A public-API snapshot: `tests/golden/api.json` holds every public name and signature, `tests/test_api_snapshot.py` fails when one is removed or changed without a deprecation, and `python scripts/snapshots.py --update` rewrites it after a deliberate change (#14).
- A typing table in D1 (the whole package at mypy level 3); `disallow_incomplete_defs` is now set, as level 3 asks (#14).
- The D manual has a bug log, D6, as the shared standard asks (#10).
- Ply groups and their drop schedule (plan P3, first part): `PlyGroup` lays `n_start`
  plies of one book ply and drops them evenly, inner plies first, to `n_end`; `PlyStack`
  holds groups inside first and gives each ply a numbered layer key (`"uc#3"`), which
  `PlyBook` reads as its ply. `PlyStack.extents` hands the stack to the geometry kernel
  as one `LayerExtent` per ply and host, so the partition mesher puts a station at every
  ply drop and no element straddles one; `drop_stations` lists them. The arc stagger
  across the wall is not in this part. `PlyStack.extents` imports the kernel's
  `LayerExtent`, which no kernel release has yet: install the kernel from its `main`
  until it does (#11).
- The shared development standard: plybook is a tool in layer 3 of the suite. Synced
  workflows (PR title and authorship, labels, the shared tests, CodeQL, release), issue
  forms, Dependabot, community files and the shared `AGENTS.md` block; the
  documentation audit (manifest 2027-q2); `CITATION.cff`, `RELEASING.md`, README
  badges; docstring coverage, doctests and a link check in `docs.yml` (#2).
- The repository: scope, rules, decision 0001 (plybook owns the ply book; the kernel
  places the bands), the plan for moving the ply book in from the orchestrator, the import
  boundary test and CI.
- The manual (U and D, with the API reference from `__all__`), built with Sphinx and
  MyST and published to GitHub Pages from `main` by `docs.yml`.
- `PlyDefinition` and `PlyBook` (plan P2): each layer key the geometry kernel reports names a
  ply with its material card, fibre angle about `e1` of the kernel's E frame (a number or a
  function of span `z`), a structural flag and a nominal ply thickness. `PlyBook.laminate(keys,
  thicknesses, z)` turns an element's keys and thicknesses, inside first, into a
  laminate-constitutive-model `Laminate` in the same order; `ply_count` and `mass_per_area`
  report plies and areal mass; `book_from_materials` makes one ply per card (#1).

### Changed

- Shared standard re-pinned: AGENTS rule 14 (log a bug when you find it) and the `conventional / bug-log` check; this repository's own rules now number from 15 (#12).
- Public text names no private repository: the orchestrator and the data
  repositories are described generically (#2).
- SCOPE.md says plybook never reads a database: the orchestrator loads blade definitions,
  layer tables and material cards and populates plybook with them or data derived from them (#7).
- SCOPE.md states plybook's remaining edges: it holds no blade or material data, design-ply
  materials come with a blade's definition, the orchestrator chooses the ply book and material
  source of a run, and no solver or section tool imports plybook. The README status is current (#6).

### Documentation

- `ARCHITECTURE.md` at the root draws the modules, the data flow from book to laminate and the import rules, as the guidelines' architecture standard asks; D3 includes it. U2 says what is public and holds the "Currently deprecated" table (none at present). The docs build renders Mermaid diagrams (`sphinxcontrib-mermaid` in the docs extra) (#15).
