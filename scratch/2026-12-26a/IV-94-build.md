# IV-94 build (2026-12-26a)

- multiinterval/reverse.py: `_hints` (new, a generator) and `_leap(..., hints)`; Fable's port (.scratch/2026-12-25-rules/iv94)
  applied by hand. differences: lazy generator (nothing computed unless both(0)), `start` for the gallop base.
- wrong hint: used only if both(n) holds; `both` is monotone, so the bisection finds the same threshold.
  distance doubling (not `2 * high`) also keeps the gallop finite for a hint n <= -1 (`_hints` yields only n > 1).
- differential (scratchpad diff.py, output repr AND warnings, hints on vs `_hints` off): seeds 1-4, 4190 cases,
  0 differ; 21 s hinted, 195 s unhinted. huge-bit exact c ends: equal.
- probes to nearest, x open +-X: 1e19 20-28 (was 62-64), 1e50 20-27 (788), 1e300 20-28 (6633), MAX 20-25 (6829);
  1e50 59 ms -> 2.1-2.5 ms, 1e300 0.96 s -> 4-6 ms (CORE-MATH running on 3 cores).
- tests (tests/test_reverse.py): test_leap_returns_the_same_branch_for_any_hints,
  test_trig_rev_far_hull_ends_in_few_branches (values pinned, at most 100 branch preimages).
- Sabotage: `if both(n)` -> `if n > 1`: leap test fails. `_hints` not passed: 12 guard cases fail.
  `2 * high` for the distance: 12 guard fail (leap test hangs on a negative hint, hit the 300 s timeout).
  returning k + (4 low + 2) step: 9 guard cases fail. (2 low + 2 passes: lands in the same double's window.)
- not checked: PrecisionLimitWarning give-up of a branch end at a probed k (not forced); gmpy2 backend; whole gate.
- final: test_reverse 261, five reverse files 296, 17 importer files 30463, doctests 138 passed; lint.sh and engine lint exit 0
