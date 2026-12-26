# IV-93 notes (fable reading agent, 2026-12-24). scripts: iv93_ex.py iv93_probe.py iv93_freq.py iv93_rev.py (same folder)
- no earlier fable note (fable.md, fable2.md, fable3.md) mentions IV-93; only d88.md item 5 and the task do.
- reproduced at 2118987: `(-0.3,-1e-20] % 0.1` = [0.0, 0.1) (python -1e-20 % 0.1 = 0.1); cos (0.0, 2pi] = [-1, 1.0) (cos(2pi_d) -> 1.0);
  sin (-pi/2, 3pi/2] = (-1.0, 1] misses -1.0 (sin is hit too, not in the task);
  sin_rev((-0.9166283267264026, 0.5934365632513043), [3506925376518223.5, 3506925376525256.5]) = [..8223.5, ..5255.5), x's own end 5256.5 (sin -0.9013, in c) lost: 2 doubles.
- far sin_rev can lose MORE than a double: c=(-0.6040480919939414,-0.49765474743214544), x=[1119900303396504.0, 6213842508248906.0] -> (1119900303396508.2, ..5.0]
  but x=[..504.0, ..510.0] (no hull) -> {[..504.0], (..508.2, ..508.4)}. the hull is smaller than the hull of the pieces: 4.2 away = 34 doubles. not monotone in x.
- outward: same strings for % and cos but correct by its own promise (real values: 0.1d - 1e-20 < 0.1d; cos(2pi_d) < 1). sin_rev outward holds the end.
- interior doubles are lost the same way and stay lost under any closed-end fix: (-0.3,-1e-20) holds -1e-19, -1e-19 % 0.1 == 0.1, result [0.0,0.1). [-1,1] % 0.1 too.
  so for % the closed-end rule is a slice of a property the class does not have (every double's python answer).
- frequency, closed end/corner's own point result not in the result (iv93_freq.py seed 7, 12000 each):
  ordinary (1e-3..1e3 log-uniform), wide: cos sin % //: 0/12000 each. decimal wide: 0. pi-multiples wide: cos 16/12000 (and sin, 1 seen in 1500), % 0.
  extreme (1e-300..1e300 + specials) wide: % by interval 58/12000, % by point 402/11494, // 20/12000 (overflow corner -inf, result (-inf, inf)).
  narrow operands (0..3 doubles wide): % 155/12000 ordinary, 51 decimal, 55 pi, 189 extreme; cos/sin 0.
  + - * / tan cosh exp atan sinh sec: 0 everywhere.
- sin_rev/cos_rev all-float c (iv93_rev.py, 300 calls each): near (|x|<100) 0, wide (1e3..1e6) 0; 1e15..1e17: 23 and 21 /300; far narrow hull: 32, 20; 1e17..1e300: 19, 20.
- code: cos/sin tie -> functions.py `_one_extremum`-style end (line ~420: `if not one_rule and ca != cb`) uses elementary.compare for two float ends; closed-wins there is ~2 lines and drops a compare.
  sin_rev: reverse.py:783 `hull if outward or not ops.mixed(c) else _to_own_ends(...)`: dropping `not ops.mixed(c)` is the fix for x's own end.
  %: modulo.py mod(): only the mixed path (`per_end`) takes closed corners (`_remainders`, `_nearest_union`, `_with_corners`).
- prototype in a scratch copy (scratchpad iv93/, tracked files untouched), three one-line patches:
  A functions.py: `if not one_rule and ca != cb` -> `if (not one_rule or not self._rounds_directed(a)) and ca != cb` (closed wins a tie of two nearest ends): cos (0,2pi] -> [-1, 1.0]. speed at par (one compare fewer).
  B reverse.py:783: `hull if outward else _to_own_ends(...)`: iv93_rev.py lost ends 23,21,32,20,19,20 -> 0 in every class (150 calls each); far sin_rev about 1.0-1.3x (noisy).
  C modulo.py: `per_end = rounded and (ops.mixed(a, b) or not outward)`: 49 of 18000 `%` results differ from current, all only a flag closing (wider), outward 0 diffs; BUT every all-float `%` takes about 2x (0.56 -> 1.07 s per 3000, 0.44 -> 0.90 by a point).
  pins: 8 trig/reverse test files 1230 tests: 5 fail with A+B = 4 pins of the old rule in tests/test_periodic_ends.py (test_lower_end_equals_the_old_rule[False-cos],
  test_an_all_float_piece_keeps_its_open_end, test_compare_is_called_in_the_tie_corner_only, test_two_floats_the_meter_cannot_order_give_the_end_closed) and the oracle of
  tests/test_far_hull_ends.py::test_the_hull_against_mpfr[tan]. test_modulo.py + 11 more files pass with C (3811). whole suite NOT run on the prototype (copy lacks tools/).
  A side effect: cos (-1.0, prev(1.0)] start becomes closed 0.5403023058681398 (the closed end's rounded value), was open.
- view: B is a real defect (hull smaller than its own pieces, loss up to tens of doubles, 7-10% of far all-float hull calls) and cheap -> build.
  A is taste, cheap, consistent with D-162 -> build with B or leave. C: do not build (2x on every float %, and interior doubles stay lost): document.
