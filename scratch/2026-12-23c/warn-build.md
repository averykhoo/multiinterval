# warn-build notes (IV-92, IV-98), worktree .claude/worktrees/agent-a3c7f63943cb4f1d9
- IV-92: warn in autodiff._times when a tangent part (not a constant's) with a float 0.0 meets an infinite factor AND the call flagged an overflow. outermost call only; solver passes skipped.
- IV-98: applicator.WATCH + note_overflow (finite operands -> inf, poles excluded) in _apply, functions.apply, pow_. warn when nested AND overflowed AND a nearest result has an inf end.
- sweep (scripts warn-build/sweep.py, 17217 values): all 226 wrong infinities warn, 1220 true-past-doubles infinities warn, no 'right' value warns.
- cmp.py/diff.py old vs new, 7510 cases: 0 result diffs; new warnings only with huge magnitudes. false alarm: gradient (x*1000.0).exp()+y warns ZERO for d/dy (0*1000.0 -> 0.0).
- timing (t.py, min of 8x7): within 3%.
- added later: _Tangent.live mask (gradient cross partials were false alarms and broke test_a_zero_derivative_stays_zero_where_the_factor_overflows); a set dd in _times' product rule is a constant's.
- IV-98 noise: none below |k|~1e120; also warns where truth is past the doubles (my call: cannot be told apart).
- missed: overflow in an op with a pole whose operand holds 0/±1 (e.g. pow with exponent set), underflow-caused wrong values (not asked).
- final: 2578 passed (autodiff, solver, warnings, functions, ops files), doctests 138 (modules + README), lint green; sab.py: live-seed/live-binary/float/outward/nested/overflow/poles/finite/pow-hook/function-hook/varies/exponent all caught; outer-gate is an equivalent mutant. old code fails 12 new tests. timing within 1.5% interleaved.
## fix round (checker warn-verify), 2026-12-24
- rebased onto claude/ecstatic-euler-uypenz (CHANGELOG conflict: both entries kept).
- poles: functions.py flags only exp/exp2/exp10/expm1/sinh/cosh; applicator pole ops skip any operand holding 0; pow_ hook dropped.
- Dual ops by hand never warn. constant-base pow special case, _times_far/_pow varies plumbing, tuple live mask dropped (int bitmask now). first derivatives: documented only (extending warns on true-past-doubles first derivatives and breaks test_a_zero_derivative_stays_zero...).
- library lines added: 176 -> 111 (applicator 20, autodiff 80, errors 4, functions 7).
- results: cmp 0 diffs/7510; sweep 17217 unchanged; truth.py seed 1: nested wrong inf 8/8 (B=300), 4/4 (B=100) warn; misc.py trig flags 530 -> 0, remaining 74 all exp-family compositions.
## second fix round
- _made(other) restored in Tangent mul/truediv, _quotient_rule, _pow (dv's live bits).
- 1e200**(2+U) stays a miss (needs pow_ hook + per-part live in _pow, ~10 lines); in the docstring.
- docs say "may"; known misses in the docstring only. tests: 10 binary ops, done guard, outward exact zero.
- q.py: 3 of 4 warn; fa.py no false alarm; mut.py all caught; cmp 0 diffs; sweep unchanged; context-engine lint clean.
