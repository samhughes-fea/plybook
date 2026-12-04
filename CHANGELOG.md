# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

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
