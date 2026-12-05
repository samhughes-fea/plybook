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
| Unknown key, unequal lengths, zero thickness, duplicate names | each raises, with a message naming the fault |

## Limits

The checks cover the binding, not the stiffness itself, which is the constitutive
model's. No test yet binds a layer list the kernel produced: that arrives with the
golden stacks of plan step P4.

## In CI

| Check | Tolerance in the test |
|---|---|
| Order and angles | exact (`test_laminate_keeps_the_kernel_order_inside_first`, `test_angle_laws_are_evaluated_at_z`) |
| Filtering | exact names; thickness to `pytest.approx` (`test_structural_only_leaves_out_mass_only_plies`, `test_leaving_out_a_mass_only_ply_closes_the_stack`) |
| $B_{11}$ against (R1.7) | $10^{-12}$ relative (`test_kernel_order_is_the_laminate_bottom_to_top`) |
| $\pm 45°$ coupling | $10^{-12}$ relative (`test_angle_sign_about_the_element_normal`) |
| Symmetric stack | $10^{-9}$ of $\max |A_{ij}|$ (`test_abd_of_a_symmetric_stack_has_no_coupling`) |
| Bad input | the error type and message (`test_bad_inputs_raise`) |

All in `tests/test_book.py`. The docstring example of `book_from_materials` runs as a
doctest in `docs.yml`.
