# rules review, 2026-12-25 (read-only agent). scripts beside this file.

## A/B so far
- who decided what: D-26 (owner, 2026-09-30) is only about REVERSE ops: x meets the exact answer before rounding; a part
  inside x rounding wholly onto one double is that double, even one x excludes. "to nearest, flags stay; an open end stays
  open" is D-47 (M12, 2026-09-25, actor unrecorded, an agent build: "to nearest, flags stay conservative"),
  rounding.py::round_piece docstring "conservative, not a promise", README rounding section.
- smallest example (b1.py, b2.py): MI('(1.0, 2.0)') / 10 -> (0.1, 0.2). exact set (1/10, 1/5); the double 0.1 is
  0.1000000000000000055 > 1/10, so it IS in the exact set and is left out. FORWARD op. mul_rev(10.0, (1.0, 2.0)) same.
  and mul_rev(10.0, (1.0, 2.0), M(0.1)) = [0.1] but x = M(0, 1) gives (0.1, 0.2): bigger x loses 0.1 (D-26's squeeze holds it only for a point x).
- forward frequency (b3.py, Fractions, 4000 calls per op, both operands open float intervals):
  calls dropping a true double at an end: + 1889 (47%), * 2500 (62%), / 2778 (69%); ends: half of the inexact open ends.
  prototype (protoB.py: close an open float end whose double is in the tight outward enclosure) == independent rule 12000/12000, adds no double outside the exact set.
- reverse frequency (b4.py, Fractions oracle, all-float c random flags): mul_rev 401 of 1495 calls lose a true double (444 doubles), sqr_rev 500 of 1492 (875). with the prototype: 0 lost, 0 non-solutions added.

## C (c1.py, flint 400 bits)
- sin_rev(0.5, M(10**20, 10**20+16383)) = [10**20]; with 10**20+1: {[1e20], [1.0000000000000002e20]}. reproduced.
- 5215 exact solutions in x, all irrational: 2608 round to 1e20 (in x), 2607 to 1e20+16384, which x does NOT hold (x ends at +16383).
  no double is an exact solution. the left-out double is one x excludes: not a lost solution.
- "add always" would add an excluded open end of x wherever x cuts through the answer (sqr_rev([2.0,3.0], (1.4142135623730951, 2]) would gain the excluded 1.4142135623730951). not acceptable. "never leave x" is D-26's rejected option (b).

## D (d1.py)
- reproduced with c = (0.197, 1.0725543356654108): union hull ends 2.307000543705656e16), _periodic_hull ends 2.3070005437056556e16].
- exact: last solution arc is offsets 339.23..341.98 from x.lo; doubles at 340 (a solution, sin 0.82) and 344 (not, sin -0.97). every solution rounds to ...6556.
  the hull is the right to-nearest end; the union's (6556, 6560) is the open enclosure of the exact peak (sin = 1, D-155 item 1), holding no double.
- rule B leaves both as they are (6560 is no solution). not a rounding-rule question; loses no double.

## E (iv94/ scratch copy, e1.py, e2.py)
- prototype was written on an older reverse.py; ported onto master (33 diff lines, _hints + 3 hunks in _leap/walk).
- 1800 random far calls (3 seeds; sin/cos/tan, float/mixed/point c, nearest and outward, float/int/Fraction/inf ends): identical output; 91.7 s -> 4.6 s.
- (-1e300, 1e300): 975 -> 5 ms; 1e50: 59 -> 2.5 ms; exact 10**300: 486 -> 2.8 ms.
- tests under protoB (runs/B_all, 57 files incl. README and module doctests, 75 s cap each): 115 failed in 8 files
  (all_float_gaps 9, far_hull_ends 4, functions 5, mixed_operand_ends 17, mixed_function_ends 52, mixed_reverse_ends 24, periodic_early_exit 3, periodic_ends 1);
  48 files pass whole, README and docstring doctests unchanged (0 failures); test_nested_derivatives hit the cap (150 passed before it).
  the failing ones are the MPFR/gap oracles that encode "an open end stays open" and a few that count calls (wrapper artefact).
- a third rule exists (C): close every open end the rounding moved (the image of the exact set under round-to-nearest, what D-26 does for a squeezed part). it adds doubles outside the exact set.

## F (f1.py, f2.py, f3.py, protoF.py)
- today: M(1)==1 False, M(1)==M(1.0) True, M(1)==O(1) True (same hash), M(1)<=1 and >=1 TRUE, 1 in M(1) True, M(0.1)+0.2 == 0.30000000000000004 False.
- prototype needs hash(point) = hash(value). then: lru_cache f(1.0) then f(M(1)) returns the float 2.0 (cache hit), f(M(2)) then f(2.0) returns a set;
  {1:..., M(1):..., 1.0:..., O(1):...} is one key; bool/Decimal/complex are not transitive unless == delegates to the value
  ({True, M(1), 1} has 2 elements, {1, M(1), True} has 1); M(0)==0 True while bool(M(0)) True and bool(0) False.
  numpy: M(1) == np.array([1,2]) becomes [True, False] (was all False). Dual, DecoratedInterval, 1788 Interval, time classes stay unequal to numbers (no chain broken).
- tests under protoF (runs/F, same 57 files): 2 failed, both pins of today's rule (test_multi_interval::test_eq_does_not_coerce, test_numpy_compat::test_equality_against_an_array_is_elementwise); nested_derivatives hit the cap.

## E tests
- on the patched copy (cwd iv94): test_reverse 248 passed; far_hull_ends, periodic_early_exit, periodic_ends, mixed_reverse_ends, pow_rev, precision_limit 351 passed.
- e3.py: _leap with arbitrary (also wrong) hints vs the original, 20000 monotone predicates: 0 differ.

## recommendations
A/B IV-106: the owner is right, but the rule at fault is not D-26: it is "to nearest an open end stays open" (D-47, agent). adopt rule B, own release after 2.2.0.
C IV-75 item 1: leave, close the item. D IV-107: leave. E IV-94: can go into 2.2.0. F IV-103: 3.0, not 2.2.0.
not checked: whole gate/fuzz on any prototype; periodic reverse ops and pow/atan2/modulo under B with an independent oracle; the cost of a real B build; "add always" was not prototyped against the pins; macOS/gmpy2 backend.
