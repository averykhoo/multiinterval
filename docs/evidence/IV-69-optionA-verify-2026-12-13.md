# IV-69 option A (D-138): build report and independent verification (2026-12-13)

FROZEN 2026-12-13 (session 2026-12-12b): the option-A builder report and the independent verifier report (PASS-WITH-NOTES); gate itf 27878 + rest 8447 passed on c:c4d09f448ff1, lint green. Scripts and logs were in .scratch and are not kept.

## Builder report

# iv69-A builder report (2026-12-13, claude-opus-5-5)

## progress
- read builder-rules, fable-crossing.md, iv69.md, iv69-hypot.md, IV-69, git diff. starting the revert of the three crossing sites.
- reverted the three crossing sites (ops.round_ends swap back, ops.crossed deleted, modulo._round_tagged swap back, functions.hypot 3 lines removed). git diff e3ff243: functions.py none; ops.py only the exact-point rule; modulo.py only exact_values + kept-tagged-end-plain line.
- re-pinned: test_a_nearest_end_crossing_an_exact_one_keeps_the_crossed_shape, test_a_hypot_end_crossing_an_exact_one_keeps_the_crossed_shape (D-29 shapes, plus not-in-closure asserts). 9 passed exit 0 with IV-69 pins.
- test_outward: docstring fixed (module + test); new tests/test_outward.py::crossed_pieces, ::nearest_doubles (the narrow
  D-29 exemption: closed [rn(v), e] only for an exact piece with e != v and rn(v) past e; a float end of the exact-read
  result, an irrational's enclosure, gives its two candidate doubles), ::check_nearest_in_the_closure, and
  ::test_nearest_lies_in_the_closure_of_outward_examples (IV-69 trial case x3, D-29 crossed cancel_minus/mod-overflow/hypot).
  hypot stays in METHODS. -k closure: 24 passed exit 0.
- Sabotage (iv69-A/sab.py, sab.log, md5 restore OK): S1 drop exact_values -> exit 1, 3 IV-69 examples red (mod, divmod,
  mod open); S2 drop the point skip in crossed_pieces (with S1 planted) -> exit 0: the loosened exemption WOULD excuse
  the point split, so the point skip is load-bearing; S3 no exemption -> exit 1, the 3 D-29 examples red.
- changelog examples checked first-hand now vs 2.1.0 (iv69-A/cl.py, both exit 0): trial M [-1/3] (was [-1/3, -0.3333333333333333]),
  O [-1/3] (was (-0.33333333333333337, -1/3]); {-5/2, 0.5} % -1/3: M [-1/6] (was {[-1/6], [-0.16666666666666666]}), O [-1/6]
  (was (-0.16666666666666669, -0.16666666666666666)); cancel_plus point (5/2 - 10**-400): both classes the exact point (was [v, 2.5]).
- background all.sh started: lint, suites (-n 4), fuzz profile mixed_ends, test_outward x1500/x600 copy, probe seeds 1-10 x4000.
- lint exit 0 (green). suite (outward, mixed_ends, modulo, functions*, extreme_floats*, crossed_piece_shape, reverse, cancel, minmax_fma, itf1788, ieee754*; -n 4): 29906 passed, exit 0, 359 s.
- HYPOTHESIS_PROFILE=fuzz test_mixed_operand_ends: 35 passed exit 0. test_outward copy x1500 closure / x600 tightly (19 cases incl. hypot, -n 4): 42 passed exit 0, 230 s.
- probe seed 1: c = D-29 crossed (cancel_minus 8, cancel_plus 10, divmod 11, mod 11, all also on 2.1.0 head) + 2 "NOT D-29"
  (mod/divmod, case 1150: `{(-inf, -3.0), [-1, 2.5)} % [-10**400]`). Checked by hand (iv69-A/c1150.py): the [0, 2.5) box
  alone gives the D-29 crossed piece `(-inf, -10**400)` (exact box piece (-10**400, -10**400 + 2.5), its high end
  overflows to nearest -inf past -10**400), and the (-inf, -3.0) box's exact piece (-10**400, 0] merges with it in the
  normalized exact result, so `crossed_pieces` (read off the normalized exact result) cannot see that box's end.
  So: a D-29 crossing at box level, hidden by the merge; same on 2.1.0. the test keeps the narrow form (only an
  exact-result piece's own ends); flagged as an open call.
- probe seeds 1-10 x4000 (all exit 0), c classified (iv69-A/classify.py): D-29 crossed cancel_minus 69, cancel_plus 88,
  mod 64, divmod 64, fma 5; D-29 crossed at box level (exact box piece merged into a larger exact piece, the extra part
  is [rn(e), e] at that piece's end e) mod 26, divmod 26; OTHER: hypot 1 (seed 8 #3078).
- hypot #3078 = a POINT SPLIT, not a crossing: hypot(10**-400, {0, [4.2e-257, 7.0]}) is the exact point 10**-400; 2.1.0
  and the reverted tree give [0.0, 1/10**400] nearest and [1/10**400, 5e-324) outward (the float piece's squares round
  outward past 10**-800 in the probe, so only one end of the squares' point reads exact). the hypot builder's stop rule
  had hidden it. PROVISIONAL fix (the round_ends exact-point rule, applied in functions.hypot): a squares point with
  either end kept is kept at both ends. pin tests/test_mixed_operand_ends.py::test_a_hypot_point_an_exact_corner_gives_stays_the_point
  (+ a closure example). Sabotage S4 (sab2.py/log): rule off -> 3 failed, exit 1; restored md5 OK.
- PROPOSED CHANGELOG (## 2.1.1), checked first-hand against the 2.1.0 package copy (iv69-A/cl.py, h3078.py):
  - with floats and exact numbers mixed (IV-62 in 2.1.0), `%` and `divmod` of an exact value that the divisor leaves as it is no longer split it in two: `MultiInterval(Fraction(-1, 3)) % MultiInterval(-inf, -2.0)` is `[-1/3]` again, was `[-1/3, -0.3333333333333333]` (`OutwardMultiInterval`: `[-1/3]`, was `(-0.33333333333333337, -1/3]`); the 2.1.0 install trial found it (IV-69).
  - the same rule across the pieces of `%`: a value both an exact and a float operand end give is exact, one point, not two: `MultiInterval({[-5/2], [0.5]}) % MultiInterval(Fraction(-1, 3))` (a scalar divisor was already right) is `[-1/6]`, was `{[-1/6], [-0.16666666666666666]}` (outward `[-1/6]`, was `(-0.16666666666666669, -0.16666666666666666)`); and an exact point of `fma`, `//`, `cancel_minus`, `cancel_plus` or `hypot` one end of which an exact corner gives stays that exact point (`hypot(10**-400, {[0], [4.2e-257, 7.0]})` starts `[10**-400]`, was `[0.0, 10**-400]`, outward `[10**-400, 5e-324)`) (IV-69).
- rerun after the hypot point fix: lint exit 0; suite exit 0; fuzz exit 0; probe seeds 8, 1 rerun exit 0, hypot OTHER gone
  (classify2.log: only D-29 crossed + box-level). BUT the x1500 closure copy went RED once (exit 1): `mod`,
  `{(-1.3199842219447736e-179, 0.0), (0.0, 3.0)} % 5/3`: nearest `{[0.0, 5/3), (5/3, 1.6666666666666667)}`, outward
  `[0.0, 5/3)`: the box (-1.3e-179, 0) gives the exact piece (5/3 - 1.3e-179, 5/3), whose low end rounds to nearest
  1.6666666666666667 past the exact 5/3 (D-29 crossing, same on 2.1.0), and that exact piece merged into [0, 5/3).
- PROVISIONAL: crossed_pieces now uses the equivalent end-only form: [round(e), e] at each end e of a non-point exact
  piece that rounds past itself (a value inside that rounds past e rounds where e does, rounding being monotone, so
  on an unmerged piece it is the same set as [round(v), e]); it also covers a box's crossing in a merged piece. still
  skips points. added that case as a closure example. sabotage rerun (sab3.log, md5 restore OK): S1 exit 1 (3 IV-69
  examples red), S2 exit 0 (point skip load-bearing), S3 exit 1 (4 crossed examples red), S4 exit 1 (3 red).
- final.sh running: lint, suite, closure copy x3000, classify over the 10 seeds with the new crossed_pieces.
- FINAL (code and tests as left): lint exit 0 green; suite (same files, -n 4) 29910 passed exit 0; closure copy x3000 /
  tightly x600 (19 cases) 44 passed exit 0, 573 s; probe c over seeds 1-10 x4000 (seeds 1, 8 rerun on the final code;
  2-7, 9, 10 on the code before the hypot point fix, which touches only hypot): every c finding is D-29 crossed:
  cancel_minus 69, cancel_plus 88, mod 90, divmod 90, fma 5; hypot 0; OTHER 0. a/b/d/unmixed-vs-HEAD: 0 in every seed.
- DONE.


## Independent verification

# IV-69 option A verification (independent verifier, 2026-12-13, claude-opus-5-5)

## progress
- HEAD (7d6b029) code == e3ff243 code: `git diff e3ff243 HEAD --stat -- multiinterval tests tools` empty.
- md5 of the 3 code files recorded in iv69-verify-md5.txt before any sabotage.
- code diff read: ops.round_ends exact-point rule; modulo.mod exact_values + _round_tagged(exact_values) + kept tagged end -> Fraction; functions.hypot point rule. nothing else in multiinterval/.
- no `crossed` helper or stop-at-exact logic left in multiinterval/ (grep `crossed`: only a docstring in functions.py:569 about _settled). round_ends/_round_tagged/hypot keep the D-29 swap (`lo > hi` swap in ops.round_ends, modulo._round_tagged unchanged branch).
- repro (iv69-verify/repro.py, new and 2.1.0 copy at iv69-verify/old, both exit 0; outputs repro-new.txt / repro-old.txt):
  trial % and divmod, M and O, matrix and scalar dividend: new [-1/3]; old M [-1/3, -0.3333333333333333], O (-0.33333333333333337, -1/3].
  {-5/2}|{0.5} % -1/3: new [-1/6] both classes; old M {[-1/6],[-0.16666666666666666]}, O (-0.16666666666666669, -0.16666666666666666)
  -- ALSO with a plain scalar Fraction(-1,3) divisor on 2.1.0 (so the report's "(a scalar divisor was already right)" is NOT confirmed).
  hypot(10**-400, {0}|[4.2e-257,7.0]): new starts [1/10**400] both; old M [0.0, 1/10**400], O [1/10**400, 5e-324). matches report.
  (2,4)%3 = {[0,1],[2,3)} new == old; (2.0,4.0)%3.0 {[0.0,1.0],[2.0,3.0)} same.
  cancel_plus point (5/2 - 10**-400): new Fraction/Fraction both classes, old Fraction/float.
- random sample (iv69-verify/sample.py, cmp.py, cmp.log; seed 12345, 3000 cases x {M,O} per pool, ops add sub mul div mod floordiv divmod[1] fma cancel_minus cancel_plus hypot; operands 1-2 pieces): all-float 6000: 0 differ from 2.1.0; all-exact 6000: 0 differ; mixed 6000: 32 differ, all mod/divmod (M 13, O 19). no exceptions.
  inspected diffs: point splits healed ([-1/3] + [-0.333..] -> [-1/3]; [0.1666..,1/6] -> [1/6]) and one flag tightening: `[-3.0,2] % [-0.1,3]` nearest was [-0.1, 3) now (-0.1, 3) == outward; cause: a box's tagged end _FromFloat(-1/10) kept exact because another box has an untagged -1/10 end (exact_values acts on non-point pieces too, not only points). exact result is (-0.1double, 3) so the new nearest is the tighter, correct set.
- soundness (iv69-verify/sound.py, seed 777, 4000 mixed cases, rational ops; exact result from the operands with every finite float read as its Fraction): new: unsound 0, nearest outside closure(O) ∪ crossed_pieces(exact) 0 (sound-new.log, exit 0); 2.1.0: unsound 0, 1 nearest-outside (a divmod point split; sound-old.log). so the test oracle sees 2.1.0's split and passes the fix.
- CHANGELOG check: values for trial and {-5/2,0.5} % -1/3 and hypot confirmed. defects: (i) "(a scalar divisor was already right)" is false: 2.1.0 `(M(F(-5,2)) | M(0.5)) % Fraction(-1,3)` also gives {[-1/6],[-0.16666666666666666]} (repro-old.txt); (ii) `hypot(10**-400, ...)` in code font: python's `10**-400` is the float 0.0, should be `Fraction(1, 10**400)`; (iii) `MultiInterval({[-5/2], [0.5]})` is not a constructor call (set arg raises TypeError); (iv) "//" in the exact-point list: floordiv's keep is `lambda v, start, closed: exact(v)` (modulo.py:500), side-blind, so a point cannot split there -- vacuous/unshown claim; fma/cancel_minus unshown (checking).
- sabotage running on a COPY (iv69-verify/sab/, never the tracked files, since a gate run is live): sab.py / sab.log.
- 2.1.0 point-split hunt (pointhunt.py seed 1, 20000 cases, fma/cancel_minus/cancel_plus/floordiv, random flags): 2.1.0 splits cancel_plus and cancel_minus points; none found for fma or floordiv. new code: none.
- sabotage on the copy (sab.py, sab.log, exit 0; copy restored byte-equal to repo, asserted): S0 baseline 174 passed exit 0; S1 exact_values not passed: exit 1, 9 failed (3 closure examples + 6 mixed_ends pins); S2 round_ends point rule off: exit 1, 2 failed (only test_an_exact_corner_beats...: the cancel_plus pin; no closure example covers it); S3 hypot point rule off: exit 1, 3 failed; S4 S1 + point skip removed from crossed_pieces: closure examples go GREEN (only mixed_ends pins red), so the point skip is what makes the exemption narrow; S5 S1 with test_outward -k closure alone: exit 1, 3 failed.
- tracked files: md5 check OK; git status unchanged (same 7 M files as at start).
## VERDICT: PASS-WITH-NOTES (code correct; CHANGELOG wording defects)
