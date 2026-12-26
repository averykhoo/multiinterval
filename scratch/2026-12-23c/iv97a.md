# IV-97 part A (branch iv97a, base c456702)

## proposed CHANGELOG entries

- `fma` gives one `IndeterminateResultWarning`, and it names `fma`: `MultiInterval.parse('[0] | [1]').fma(MultiInterval.parse('[inf] | [1]'), -inf)` gave two, named `mul` and `add`. Results are unchanged (IV-97).
- `%` by a number, `sin`, `cos`, `tan` and `cot` of a set of hundreds of pieces that reach both ends of the range and never meet no longer take time cubic in the pieces: `x % 1` for 500 pieces `[2k + 9/10, 2k + 21/20]` takes 0.07 s, was 24 s; `sin` of 800 pieces 0.1 s, was 1.6 s. Same results and warnings (IV-97).
- the reverse operations of a `MultiInterval` with a bounded `x` no longer take time quadratic in the pieces: `abs_rev(c, MultiInterval(-1, 10**6))` for a `c` of 2400 pieces takes 0.05 s, was 3.7 s. Same results (IV-97).
- `sin_rev`, `cos_rev` and `tan_rev` over a piece of `x` that is sure to hold more than 1000 solutions give its hull without listing them first: `sin_rev(0.5, MultiInterval(0, 6000))` takes 2 ms, was 0.3 s. Same results and `HullWarning` (IV-97).
- `newton` and `solve` take an int `tol` past the largest double, as they do a `Fraction`: `tol=10**400` raised `OverflowError` once a step left an int or Fraction end of more than 256 bits (IV-97).
- `solve` calls `F` once at a box that is a point, was twice: `solve(F, [0, 0])` is one call (IV-97).
- clearer errors, of the same types: a reverse operation with a `DecoratedInterval` and an operand of a wrong type asks for a `DecoratedInterval` (`mul_rev('a', DecoratedInterval(1))` asked for a `MultiInterval`, which it refuses); `sum_`, `sum_abs`, `sum_sqr` and `dot` report a wrong `rounding` before anything about the operands (`sum_([nan], rounding='x')` named the nan); `TruthSet([2])` is `a TruthSet holds only True and False, got 2`, was `frozenset({2})`, and `TruthSet(True)` says that it takes an iterable (IV-97).

(3, 4, 5, 9, 11, 15, 16 are internal: no entry)

## notes

- old (c456702) against new, same seeded inputs in two processes, repr of the cuts (values, types, flags) and every
  warning's category and text: sin/cos/tan/cot/% 10000 cases, reverse ops 10000, trig reverse ops 18000 with
  ENUMERATION_CAP patched to 1, 3, 5, 8, 30 in both (about 13600 shortcuts taken), 60 at the real cap: 0 differ.
  fma 6000: results all equal, 1048 warn, each now once and named fma
- 18: the shortcut needs a sure lower bound on the pieces: gaps wider than 2**-19 seen in one period, |x| <= 2**30, ends
  of c up to 4096 bits (else a give-up's PrecisionLimitWarning of an inner branch would be lost). elsewhere it lists as before
- 24: an int tol within the doubles still goes through float, so the shortening grid is the same
- 3: the two unreachable `raise _Retry` guards (sinh, tanh) are left: harmless, and not part of the fix
- elementary.py changed (3, 4, 5): `tools/coremath.py status` will list it; _gmpy2.py is a BACKEND_FILE
