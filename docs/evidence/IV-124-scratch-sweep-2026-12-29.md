# IV-124: findings kept from the `.scratch/` sweep of 2026-12-29

FROZEN 2026-12-29 (session 2026-12-29d): what three read-only agents found in `.scratch/` and in no tracked file. Each
line is as its source gave it on its date. Only what is marked "read" was looked at again in the code on 2026-12-29;
nothing was re-run.

## Test gaps
- IV-19 (`backlog-2026-12-10/verify-IV-19.md`): "solver.solve (system solver) restored to the original catch_warnings
  -> GREEN: the solve() span has no thread guard. Coverage gap". Read: `tests/test_warnings_threadsafe.py` still covers
  only ieee, quietly and newton.
- IV-12, IV-13 (`backlog-2026-12-10/verify-IV-12-IV-13.md`): the Taylor tests for atan and exp "catch a REMOVED bound but
  not a weakened factor (2m+2 -> m) ... the +2 rounding slack is not pinned".
- IV-10 (`board-2026-12-11/verify-IV-10.md`), the float-operand test: "nearest containment is one-sided per piece; a
  float path that shrinks a piece ... still passes"; "`reach` skips infinite cuts (default=0) ... a future pool with inf
  would let a 'bounded hypot of an unbounded operand' bug pass".
- IV-9 (`wf-night-2026-12-06d/notes-IV-9.md`): "530/532 (periodic walk) not probed numerically: constants never meet user
  cuts there" (`reverse.py` line numbers of 2026-12-06). Line 416 stays `intersection` because "exact 0 is true of the
  quotient's open end (0/y = 0 exactly)".
- IV-17: the "1 TIMEOUT" in its log is the sabotage row `m16-jac-over-box` (`solver.py`: `c.closed_hull` replaced by `c`
  in `hull = [DecoratedInterval(c.closed_hull) for c in box]`, against `tests/test_solve.py`), killed after 1640.8 s: that
  break never got a red or a green.

## Tools and tidying
- `tools/sabotage.py::verdict_of` (`board-2026-12-11/verify-IV-10.md`): "labels each red 'ERROR ... weak catch' because
  pytest exits 2: that is xdist's 'stopping after 1 failures' Interrupted (maxfail)". Read: any exit 2 still returns ERROR.
- `multiinterval/literals.py` uses `elementary._Work()` with the old explicit API (`2026-12-08b/iv46-build-A3.md`:
  "Cleanup for later (lead): move literals onto the contextvar meter"). Read: still so.

## Tests that failed under load (2026-12-14, `gate:gmpy2` on a loaded laptop; alone "17 passed")
- `test_long_arguments::test_a_former_stall_returns_within_a_bound` (5 cases), `test_reverse::test_isotone`,
  `test_time_interval::test_arithmetic_is_the_numeric_one` and `::test_aware_readings_are_zone_invariant`,
  `test_detect_first::test_a_base_near_1_returns_within_a_bound[400000]`, three tests of `test_ci_watch`,
  `test_sabotage_tool::test_a_timeout_kills_the_tree_and_restores`.
- On 2026-12-07, `test_time_pandas::test_pandas_and_numpy_scalars_on_the_left_are_the_numeric_ones`: hypothesis
  DeadlineExceeded (277 ms > 200 ms) under load, passes alone on gmpy2.

## Measurements
- The work meter (`iv46-build-A3.md`, K = 64000): "sin and sinh both ~0.12 ns/unit per iteration (0.105-0.128); pow ~0.25
  ns ... so 2^36 is ~8 s nominal for the named functions".
- D-118's threshold (`IV-51-verify/report.md`): "e=2000000: rel gap 2**-8101 ordered, 2**-8202 refused".
