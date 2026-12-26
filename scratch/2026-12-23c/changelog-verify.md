# IV-99 changelog verify (independent), 54840a7 vs v2.1.1
- released sections byte-identical to 32074b4 and to v2.1.1 (cmp): OK; only CHANGELOG.md differs
- batch a (python examples, 2.1.1 vs new; harness ex.py): all as claimed but:
  * F1 `P('[1.0] | [inf]').fma(0, F(1,10))` is `[0.1]` on 2.1.1 too: "was `[1/10]`" is FALSE vs 2.1.1 (regression inside Unreleased)
  * F2 to_pandas: offset of 1.500001 s is NOT refused (pandas reads it right); text says every fractional offset is
  * minor: derivative(log, -1) now also warns EmptySetPropagationWarning
- batch b (107 more expressions): all as claimed so far. to look at: the IV-88 far-x example changed from one piece (2.1.1) to many pieces with one-double holes (new)
- mypy snippet: 11 errors on 2.1.1, none new: type claims OK. public names: only _gmpy2.rounded_inverse_trig (private module) gone: OK
- to_pandas: 20 of 1500 random fractional offsets refused; the text reads as all
- F3 (open): cos_rev(far x, IV-88 example): 2.1.1 gives one piece holding 24/24 doubles incl. the closed end; new gives 24 pieces and drops 17 doubles that are true solutions. "can still lose a closed end" is wrong vs 2.1.1 for this example, and results shrank with no bullet. bisecting.
- F3 bisected: 304a68f (IV-87). at x ~6.7e17 a mixed c: 24/24 doubles before, 0/24 since; at 3e16, 5e15, 1e15 both versions lose the same (74/751, 1728/3001, 2141/3001)
- random differential (dif.py/cmp.py in /tmp/tmp.eAgzJq9K9J): Outward 42150 calls, 13 diffs: only x//0 warnings, min/max type, sec/sech 1.0->1, size. min/max also DROPS an exact type (exact end not reached): `(-27/5,5) max [-6.2e164,5.0]` 5] -> 5.0]  (old bullet said it, new text lost it) = F4
- nearest 43274 calls, 369 diffs. not covered by the new text:
  * F5 atan2 value/type changes besides gaps (old bullet 21 said "treated as exact"): `[0.0,2] atan2 [-3.0,21/5]` 0 -> 0.0; `(-2.6,inf) atan2 [1/100000,64/5]` end 1.5707963267948968) -> ...66)
  * F6 `%`: a divisor's exact end kept: `[-6,4.77e189] mod [1/5,1/2]` 0.5] -> 1/2]  (old: "keeps that type in more cases than before", lost)
  * F7 "a result only grows" (hull) false: tan_rev([-7/10,-0.7), [-5.907816713568456, inf)) `[-3.752318617979002` -> `(-3.752318617979002`
- edge differential: Outward 51694/51749 same, again only the named kinds -> blanket Outward claim HOLDS (sets). all-exact: only x//0 warnings differ -> holds.
- nearest edge: tan_rev([1/10,1e18), [1e18,1.7e308)) `[1e+18` -> `(1e+18` : checking whether 1e18 is a solution
- tan(1e18) = -8.39, no solution: the lost end was wrong before. hull.py (838 calls, truth by mpfr): no hull result lost an end that is a solution; but "only grows" is false (an end that is NO solution can go)
- F10: `%` own-remainder claim false as written: 11/5 in `[1/2,11/5] % [23/5,10.0]` goes 11/5 -> 2.2, 13/5 -> 2.6 in `[1.5,13/5] % [-5.6,18.0]`: the outermost of exact value and double wins, both directions
- F11 `solve` at a point: 2.1.1 already calls F once (all 9 systems tried) -> "was twice" false; `tol=10**400` works on 2.1.1 (the 256-bit rounding that raised came with IV-76, after 2.1.1) -> not a change
- F12 round with numpy int ndigits: signed ones raised too (OverflowError); com for dac true (round([-500],np.int8(-3)))
- F13 reverse op beside an exact end of 20000 bits: sin_rev 0.01 s -> 6 s, cosh_rev 0.00 -> 3.7 s; 60000 bits over 12 s. "up to twice as long" (price bullet) false there
- atan2 also all-float: `MultiInterval(-0.5, 0.2).atan2(MultiInterval(-inf, 6))` 3.1415926535897936) -> 3.141592653589793]
- all-exact: no differences in results in any seed. worktree clean, detached at 54840a7
- elsewhere (not in 54840a7): 1a124cb undocuments the 3-field from_pieces; d80a61a adds StepLimitWarning: neither has a CHANGELOG change
VERDICT: FAIL, 12 corrections (F1..F13), see handback
