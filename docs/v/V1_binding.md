# V1 · Binding layer keys to a laminate

## Scope

Checks [R1](../r/R1_binding.md): that the kernel's layer keys and thicknesses become
the laminate (R1.3) in the right order, with the right angles and thicknesses, and
that bad input is refused.

## Method

Small books of two default-library materials (E-glass/epoxy and T300/5208) are bound
to stacks whose laminates are known by hand. Two checks go through the stiffness, so
that a wrong order or a wrong angle sign shows as a wrong number rather than only as a
wrong label:

- **Order.** Two equal T300/5208 plies, $0°$ inside and $90°$ outside. (R1.7) gives
  $B_{11} = \tfrac12 t^2 (Q_{22} - Q_{11})$, negative; $Q_{11}$ and $Q_{22}$ are read
  from the $A_{11}$ of a single $0°$ and a single $90°$ ply. Reversing the keys must
  reverse the sign.
- **Angle sign.** A $+45°$ ply and a $-45°$ ply (the second given as an angle law)
  must have $A_{16}$ of opposite sign, and the balanced pair $A_{16} = 0$.
- **General materials.** T300/5208 is written as a full $6 \times 6$ stiffness and a
  6-component expansion in axes turned by $\phi = 30°$, so it has $C_{16}$, $C_{26}$,
  $C_{36}$, $C_{45}$ and $\alpha_{12}$ terms. In an unsymmetric stack at ply angle
  $20°$ it must match the orthotropic card at $50°$, (R1.9), in the ABD and in the
  resultants of a temperature change. The turned expansion is written out by hand in the
  test, not taken from the constitutive model.
- **Angles from a fibre rule**, (R1.10). On a circular cylinder a geodesic keeps its start
  angle, here $10°$, and a ply laid along the chord direction runs round the circle, $90°$
  from the axis. The kernel evaluates both rules, on a shell mesh and on a section cut, and
  the book binds the angles. The book gives the rule plies $99°$ of their own, so an angle that
  is not passed on shows. The section model then builds the section from the cut, on the
  suction and the pressure side, and its 6 x 6 stiffness must be that of a book with the
  constant angle.

## Results

| Check | Result |
|---|---|
| Kernel order kept, inside first = bottom first | exact |
| Constant angle and angle law $\theta(s) = 10 s$ at $s = 2.5$ m | $45°$ and $25°$, exact |
| Laminate thickness, (R1.4) | the sum of the layer thicknesses, to rounding |
| `structural_only` drops the mass-only ply and closes the stack | thickness 4 mm to 2 mm, exact |
| $B_{11}$ of the $[0/90]$ stack against (R1.7) | agrees to $10^{-12}$ relative; reversed order gives $-B_{11}$ |
| $A_{16}$ of $+45°$ and $-45°$ plies | equal and opposite to $10^{-12}$; balanced pair zero to $10^{-12} A_{11}$ |
| Symmetric stack $[45/0/45]$ | $\mathbf B = 0$ to $10^{-9}$ of the largest $A_{ij}$ |
| General card at $20°$ against the orthotropic card at $50°$, (R1.9) | ABD and thermal resultants agree to $10^{-10}$ of their largest entry |
| Stiffness with a $C_{14}$ term, expansion with an $\alpha_{23}$ term, (R1.8) | each refused when the ply is defined, naming the ply |
| Kernel's angles bound, (R1.10): geodesic and fixed direction on a mesh and on a cut | $10°$ to $10^{-4}$ degrees, $90°$ to $10^{-6}$ degrees |
| Section stiffness with rule plies against a book with the constant angle | agrees to $10^{-8}$ of the largest entry; with the angle not passed on it differs by more than 1 % |
| Unknown key, unequal lengths, zero thickness, duplicate names | each raises, with a message naming the fault |

## Limits

The checks cover the binding, not the stiffness itself, which is the constitutive
model's. The section check restrains the walls' in-plane bending: it tests the angles that
reach the section, not the section model's treatment of its walls.

## In CI

| Check | Tolerance in the test |
|---|---|
| Order and angles | exact (`test_laminate_keeps_the_kernel_order_inside_first`, `test_angle_laws_are_evaluated_at_z`) |
| Filtering | exact names; thickness to `pytest.approx` (`test_structural_only_leaves_out_mass_only_plies`, `test_leaving_out_a_mass_only_ply_closes_the_stack`) |
| $B_{11}$ against (R1.7) | $10^{-12}$ relative (`test_kernel_order_is_the_laminate_bottom_to_top`) |
| $\pm 45°$ coupling | $10^{-12}$ relative (`test_angle_sign_about_the_element_normal`) |
| Symmetric stack | $10^{-9}$ of $\max |A_{ij}|$ (`test_abd_of_a_symmetric_stack_has_no_coupling`) |
| General materials, (R1.9) | $10^{-10}$ of the largest entry (`test_a_general_card_binds_as_the_orthotropic_one_it_is`) |
| Not monoclinic, (R1.8) | the error type and message (`test_a_card_not_monoclinic_about_the_ply_normal_is_refused`) |
| Kernel's angles bound where given, (R1.10) | `pytest.approx` (`test_the_kernels_angles_bind_where_a_rule_gave_one`, `test_kernel_angles_stay_aligned_when_mass_only_plies_go`, `test_kernel_angles_must_match_the_keys`) |
| Kernel's angles on a mesh and a cut | $10^{-4}$ and $10^{-6}$ degrees (`test_the_book_binds_the_angles_the_kernel_evaluates_from_its_rules`, `test_the_book_binds_the_angles_of_a_section_cut` in `tests/test_groups.py`) |
| Rule plies in the section model | $10^{-8}$ of the largest entry (`test_the_section_model_takes_the_kernels_fibre_angles` in `tests/test_consumers.py`; runs where the section model is installed) |
| Bad input | the error type and message (`test_bad_inputs_raise`) |

The others are in `tests/test_book.py`. The docstring example of `book_from_materials` runs as a
doctest in `docs.yml`.
