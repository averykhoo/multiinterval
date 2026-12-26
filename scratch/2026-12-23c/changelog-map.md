# IV-99 changelog map: old Unreleased bullet -> new place

| # | first words | new place |
|---|---|---|
| 1 | results change: to nearest, `cos` and `sin` of a `MultiInter | results/cos sin ends, first sub-bullet |
| 2 | results change: to nearest, the hull `sin_rev`, `cos_rev` an | results/reverse ops, hull sub-bullet (merged with 64) |
| 3 | docs: to nearest, `%` and `//` can leave out python's answer | docs/% and // closed end |
| 4 | `derivative`, `gradient` and `jacobian` of a `MultiInterval` | attention/new warnings, derivative (stale 'results unchanged' dropped; merged with 98 text in it) |
| 5 | `sum_`, `sum_abs`, `sum_sqr`, `dot` and the 1788 layer's tak | fixed/other, reductions (with 7) |
| 6 | the same reductions refuse a numpy `timedelta64` (TypeError) | attention/timedelta64 refused (with 8) |
| 7 | `ieee1788.sum_abs` and `sum_square` give `inf` for an infini | fixed/other, reductions (with 5) |
| 8 | a numpy array of `timedelta64` or `datetime64` meeting a `Mu | attention/timedelta64 refused (with 6) |
| 9 | `MultiInterval.expand` with floats and exact numbers mixed c | results/expand rounded once |
| 10 | `size` (and `Size + Size`) with floats and exact numbers mix | results/size (with 41, 80) |
| 11 | `del` of an attribute of a `TruthSet`, `POS_INF` or `NEG_INF | attention/del |
| 12 | `MultiInterval.parse` and `OutwardMultiInterval.parse` (and  | fixed/clearer errors, parse (with 76) |
| 13 | `solve` narrows a box by each row of `F` by itself where the | faster/solve |
| 14 | `gradient`, `jacobian` and `solve` call `F` once per jacobia | faster/jacobian once (with 71); summary |
| 15 | python 3.12.5 or later is required (was 3.12). On 3.12.0 to  | attention/python 3.12.5; summary |
| 16 | with floats and exact numbers mixed, `%` and `divmod` of a ` | results/no false gap (with 17, 18, 21, 22, 33) |
| 17 | the same for `+`, `-`, `*` and `/` of a `MultiInterval` with | results/no false gap; isolated exact point sub-bullet |
| 18 | the same for all-float operands of every one of these: a `Mu | results/no false gap |
| 19 | `sin_rev`, `cos_rev` and `tan_rev` with a float `c` in a `Mu | fixed/hangs, sin_rev (with 20 first half) |
| 20 | `sin_rev`, `cos_rev` and `tan_rev` with a float `c` in a `Mu | fixed/hangs (OverflowError); results/reverse ops, round-out sub-bullet (the 10**20+1 example) |
| 21 | `atan2` of a `MultiInterval` rounds every part of a pair of  | results/no false gap (atan2) |
| 22 | the same for `**` with an even exponent and for `expand`: `x | results/no false gap; isolated point under 17's sub-bullet; irrational-power limit |
| 23 | an end of a mixed `%` or `divmod` that only rounds to an exa | results/exact type, % or divmod end |
| 24 | `round` and `round_ties_away` of a `DecoratedInterval` take  | fixed/other, round |
| 25 | an int past python's 4300-digit limit on `str` no longer bre | fixed/time sets, 4300 digits |
| 26 | docs: what `OutwardMultiInterval` promises for `A ⊆ B` was w | docs/A subset B |
| 27 | `newton` and `solve` no longer run for ever on int or Fracti | fixed/hangs, newton and solve |
| 28 | `newton` and `solve` split a piece by its exponents also whe | fixed/hangs, newton and solve (with 29) |
| 29 | `newton` and `solve` bisect a piece whose width is past the  | fixed/hangs, newton and solve (with 28) |
| 30 | the derivative of `x / c`, `c / x`, `reciprocal()` and `root | fixed/derivatives, x / c |
| 31 | docs: `derivative` encloses `f'` at the points where every o | docs/derivative encloses |
| 32 | `sqr_rev`, `pown_rev`, `cosh_rev`, `mul_rev`, `pow_rev1` and | results/reverse ops, first sub-bullet |
| 33 | with floats and exact numbers mixed, `cosh`, `sech`, `cos` a | results/no false gap |
| 34 | `sin_rev`, `cos_rev` and `tan_rev` no longer slow down with  | faster/reverse ops (with 69) |
| 35 | `union`, `intersection`, `difference` and `symmetric_differe | attention/DateTimeInterval naive and aware |
| 36 | `to_pandas()` of a `DateTimeInterval` never moves an end: pa | attention/to_pandas offset |
| 37 | an object array of `TimeDeltaInterval`s times or divided by  | new/object array of TimeDeltaInterval |
| 38 | a piece written as a point of one exact and one float number | results/exact type, parse and from_pieces |
| 39 | `MultiInterval.parse` of text that is only white space is th | new/parse of white space |
| 40 | a bound of a wrong type is a `TypeError` whichever side it i | attention/wrong-type bound |
| 41 | `size` of a set with float ends has the exact length, rounde | results/size |
| 42 | `x // 0` and `divmod(x, 0)` of a non-empty `x` no longer add | fixed/other, x // 0 |
| 43 | `TruthSet` of 1, 0 or a numpy bool holds the python bool: it | fixed/other, TruthSet bool |
| 44 | `minimum` and `maximum` give an end that an exact and a floa | results/minimum and maximum; faster/minimum and maximum |
| 45 | `cos` of a `MultiInterval` piece `[-x, x]` with x a float at | results/cos sin ends, [-x, x] |
| 46 | `sin` and `cos` of a piece with an open int or Fraction end  | results/cos sin ends, exact type either order |
| 47 | with floats and exact numbers mixed, `fma` and `hypot` of a  | results/closed end, first sub-bullet; fma factor 0 under results/fma (with 66) |
| 48 | the same for `%`, `//` and `divmod` (`//` only past 2**53, w | results/closed end, first sub-bullet; exact type, own remainder; faster/price |
| 49 | `cancel_minus`, `cancel_plus` and `//` of a `MultiInterval`  | results/exact type, cancel_minus |
| 50 | with floats and exact numbers mixed, `+`, `-` and `expand` o | results/closed end, first sub-bullet; faster/price (old 'was 0.3' corrected; the parse example with no change vs 2.1.1 dropped) |
| 51 | the derivative of `u ** v` with a set or `Dual` exponent is  | fixed/derivatives, u ** v |
| 52 | the derivative of `asinh`, `acosh`, `atan`, `acot` and `acot | fixed/derivatives, asinh |
| 53 | the derivatives of `tanh`, `coth`, `asin`, `acos`, `atanh`,  | fixed/derivatives, tanh |
| 54 | derivatives of powers and roots at extreme arguments are rig | fixed/derivatives, powers and roots |
| 55 | a derivative of zero stays zero where the op's own derivativ | fixed/derivatives, zero stays zero (stale 'with no warning' replaced by the warning of 4) |
| 56 | points outside the domain of `log`, `log2`, `log10`, `log1p` | results/points outside the domain |
| 57 | derivatives nest, to any depth: a `derivative`, `gradient` o | new/derivatives nest and its rules; attention/Dual tied to its derivative; summary |
| 58 | an aware pandas `Timestamp` whose local year is outside 1 to | fixed/time sets, Timestamp |
| 59 | the `ValueError` of `to_pandas()` for an end past its range  | fixed/time sets, to_pandas ValueError |
| 60 | docs: the README says what works between sets and a pandas ` | docs/README pandas and Dual (with 78) |
| 61 | the one-argument functions, `rootn` and `log` to a base of a | results/closed end, one-argument functions |
| 62 | the same for `sin` and `cos` of a `MultiInterval` piece with | results/closed end, sin and cos with an extremum |
| 63 | the reverse ops `sqr_rev`, `pown_rev`, `cosh_rev`, `sin_rev` | results/reverse ops, mixed-end sub-bullet; faster/price |
| 64 | the hull that `sin_rev`, `cos_rev` and `tan_rev` give for a  | results/reverse ops, hull sub-bullet; faster/price (the far-x examples dropped, the limit kept) |
| 65 | the reverse ops give one `PrecisionLimitWarning` where they  | attention/new warnings, reverse ops |
| 66 | `fma` of a `MultiInterval` with floats and exact numbers mix | results/fma with an infinity |
| 67 | `fma` gives one `IndeterminateResultWarning`, and it names ` | fixed/other, fma one warning |
| 68 | `%` by a number, `sin`, `cos`, `tan` and `cot` of a set of h | faster/% and trig on many pieces |
| 69 | the reverse operations of a `MultiInterval` with a bounded ` | faster/reverse ops |
| 70 | `newton` and `solve` take an int `tol` past the largest doub | fixed/hangs, newton int tol |
| 71 | `solve` calls `F` once at a box that is a point, was twice:  | faster/jacobian once, last sentence |
| 72 | clearer errors, of the same types: a reverse operation with  | fixed/clearer errors, reverse ops, rounding, TruthSet |
| 73 | `MultiInterval.from_pieces` of an item that is no `(lo, hi)` | fixed/clearer errors, from_pieces |
| 74 | type checkers see the class of a computed value: the constru | new/type checkers |
| 75 | type checkers and editors see the 29 elementary functions of | new/type checkers |
| 76 | every error of `MultiInterval.parse` shortens a long text, a | fixed/clearer errors, parse |
| 77 | the `OverflowError` for an end past `timedelta`'s or a naive | fixed/time sets, OverflowError message |
| 78 | the docs say which functions a `Dual` does not have (`atan2` | docs/README; Typing classifier under new/type checkers |
| 79 | `acot` and `acoth` of a huge exact number answer at once: `O | faster/acot and acoth |
| 80 | the sizes of two sets whose lengths overflow to opposite inf | results/size |
| 81 | `cos`, `sec` and `sech` of a set with a closed end at the fl | results/cos sin ends, closed 0.0 |
| 82 | the derivative of `atan`, `acot` and `acoth` underflows to 0 | fixed/derivatives, atan underflow |
| 83 | the second derivative of `rootn(n)` for n >= 4 and of a frac | fixed/derivatives, atan underflow bullet, last sentence (the 'was [-inf]' dropped: nesting is new since 2.1.1) |
| 84 | `newton` and `solve` refuse a `tol` or `max_steps` that is n | attention/newton and solve tol and max_steps |
