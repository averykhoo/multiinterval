# changelog

## Unreleased

- `sum_`, `sum_abs`, `sum_sqr`, `dot` and the 1788 layer's take a real wider than a double (`np.longdouble`, gmpy2's `mpfr`) at its exact value, as the constructors do; each was rounded to a double before the exact sum, so `sum_([np.longdouble(1) / 3], rounding='up')` could lie below its operand (IV-73).
- the same reductions refuse a numpy `timedelta64` (TypeError), as every other place that takes a number; `np.timedelta64(3, 'ns')` was 3 (IV-73).
- `ieee1788.sum_abs` and `sum_square` give `inf` for an infinity beside a nan whatever its real type: `[np.float32('nan'), np.float32('inf')]` was nan (IV-73).
- a numpy array of `timedelta64` or `datetime64` meeting a `MultiInterval`, `DecoratedInterval` or `Dual` is a TypeError for every unit, empty or not, as its scalars are: `np.array([3], 'm8[ns]') + MultiInterval(1)` was `[4]`. `==` and `!=` still answer, nothing equal (IV-73).
- `MultiInterval.expand` with floats and exact numbers mixed computes each end exactly and rounds it once: `MultiInterval(Fraction(5, 3)).expand(2.0)` is `[-0.3333333333333333, 3.6666666666666665]`, was `[-0.33333333333333326, 3.666666666666667]`; an exact number past the doubles no longer raises `OverflowError` (`MultiInterval(0.5).expand(10 ** 400)` is `[-inf, inf]`, as `+` gives), and open exact ends that round to one double keep that point instead of giving the empty set (IV-73).
- `size` (and `Size + Size`) with floats and exact numbers mixed is the exact length rounded once, and no longer raises `OverflowError` for an exact end past the doubles: `MultiInterval(0.5, 10 ** 400).size` has length `inf` (IV-73).
- `del` of an attribute of a `TruthSet`, `POS_INF` or `NEG_INF` is an `AttributeError`; `del TruthSet.TRUE.values` succeeded and broke the shared constant (IV-73).
- `MultiInterval.parse` and `OutwardMultiInterval.parse` (and `fmt.parse`, `fmt.parse_value`) of a non-str raise `TypeError: expected a str, got int`, as the 1788 text functions do; was `object of type 'int' has no len()` or `re`'s own message. Still a `TypeError` (IV-71).
- `solve` narrows a box by each row of `F` by itself where the preconditioned step does little, and bisects the coordinate that moves `F` most instead of the widest: n = 3 systems with two zeros and one quadratic row take 2 to 12 times fewer calls of `F` (one that took 90 s takes 12 s); systems with several quadratic rows gain less, and a few cost more, the worst measured 1.3x the calls. The enclosures `solve` returns can differ in their unproved boxes: a zero on a corner of the splits can have more, or fewer, slivers beside it (IV-15).
- `gradient`, `jacobian` and `solve` call `F` once per jacobian instead of once per variable, the partials carried side by side: the same results, a whole `solve` 1.2x to 2.0x faster on the systems measured (n = 2 to 8). An `F` that looks at a `Dual`'s derivative (its own chain rule, a print, a comparison) gets one call per variable as before, after a first one that is thrown away, so it can be slower than before by up to one call per jacobian (more when nested) (IV-65).
- python 3.12.5 or later is required (was 3.12). On 3.12.0 to 3.12.4 python itself rounds the base of `Fraction ** interval` to a float before the library sees it, so `Fraction(1, 3) ** OutwardMultiInterval(2)` did not contain 1/9; the README's "python version" has the details and a workaround (IV-70).
- with floats and exact numbers mixed, `%` and `divmod` of a `MultiInterval` have a gap only where the exact result has one: each part's result was rounded before the union, which could lose a point. `x % MultiInterval.parse('(-inf, -2)')` for `x = MultiInterval.parse('(-2, 4.244776083817099e-257)')` is `(-inf, 0]`, was `{ (-inf, -2.0) , (-2, 0] }`. All-float operands are unchanged and can still show such a gap; `OutwardMultiInterval` never had it (IV-68).
- the same for `+`, `-`, `*` and `/` of a `MultiInterval` with floats and exact numbers mixed: `MultiInterval.parse('(0.0, 1.0)') + (MultiInterval(0) | MultiInterval(1 - Fraction(1, 10**20)))` is `(0.0, 2.0)`, was `{ (0.0, 1.0) , (1.0, 2.0) }`. Only the pieces beside such a gap change: they become one, its outer ends as they were. `mul_rev` divides, so it changes the same way. One kind of value is left out that was in the result before: where the exact result has an isolated point that exact operands give as an exact number and floats give as its double, the result is that one exact point, and python's own float answer is then not a member. `(MultiInterval(Fraction(-1, 2)) | MultiInterval(0.5)) / (MultiInterval(-3.0) | MultiInterval(3))` is `{ [-1/6] , [0.16666666666666666] }`, without `0.5 / -3.0`; it was `{ [-1/6] , [-0.16666666666666666] , [0.16666666666666666] }`. `%` already did this. All-float, all-exact and `OutwardMultiInterval` results are unchanged (IV-72).
- `sin_rev`, `cos_rev` and `tan_rev` with a float `c` in a `MultiInterval` no longer run for ever when `x` lies between two far-out neighbouring doubles or past the largest one: the solutions there round onto doubles, and those are the answer. `sin_rev(0.5, MultiInterval.parse('(1e+20, 1.0000000000000002e+20)'))` is `{ [1e+20] , [1.0000000000000002e+20] }`; `OutwardMultiInterval` was never affected (IV-74).
- `sin_rev`, `cos_rev` and `tan_rev` with a float `c` in a `MultiInterval` no longer raise `OverflowError` when `x` has an int or Fraction end past the largest double: a solution there rounds to inf, so `sin_rev(0.5, MultiInterval(2**1024, 2**1024 + 50))` is `[inf]`. Where an int or Fraction end of `x` lies between two doubles and every solution in that part of `x` rounds out of it, the answer is the double they round to, and only if there is a solution: `sin_rev(0.5, 10**20 + 1)` is `{}`, was `[100000000000000000001]` (IV-74).
- `atan2` of a `MultiInterval` rounds every part of a pair of pieces as float when either piece has a float end. A part with no float end of its own, such as `(0, inf)` beside x = 0, was treated as exact: `MultiInterval.parse('(0, inf)').atan2(MultiInterval(-1.0, 1.0))` is `(0.0, 3.141592653589793)`, was `{ (0.0, 1.5707963267948966) , (1.5707963267948966, 3.141592653589793) }`. All-exact pairs and `OutwardMultiInterval` are unchanged (IV-74).
- the same for `**` with an even exponent and for `expand`: `x ** 2` for `x = MultiInterval.parse('(-1.1, 0]') | MultiInterval(Fraction(1.1) - Fraction(1, 10**20), 9, start_closed=False, end_closed=False)` is `[0, 81)`, was two pieces with a sliver just above `1.2100000000000002` missing; as for `/`, an exact point that floats give as its double is the exact point alone (`(MultiInterval(-0.1) | MultiInterval(Fraction(0.1))) ** 2`). For `**` with a set as the exponent, only a gap between rational powers is filled; one that turns on an irrational power (`MultiInterval.parse('(2.0, 4.0)') ** (MultiInterval(1) | MultiInterval(2 - Fraction(1, 10**20)))`) stays (IV-72).
- an end of a mixed `%` or `divmod` that only rounds to an exact number inside the exact result is a float: `MultiInterval.parse('[-46/9, -2.5)') % (MultiInterval.parse('[0.49999999999999994, 1/2)') | MultiInterval(3, 3 + Fraction(1, 10**20), start_closed=False, end_closed=False))` has a first piece `[0.0, 0.5)`, was `[0.0, 1/2)`. An end that is an exact number of the exact result keeps that type in more cases than before. Values and flags are unchanged (IV-72).
- `round` and `round_ties_away` of a `DecoratedInterval` take a numpy int `ndigits` as the python int it is: `round(np.int8(-3))` could give the decoration `com` for `dac`, and an unsigned one raised `ZeroDivisionError`, `OverflowError` or `ValueError` (IV-77).
- an int past python's 4300-digit limit on `str` no longer breaks a time set or a `Size`: `str` of a `DateTimeInterval` or `TimeDeltaInterval` and `repr` of a `Size` write it in hex, as `MultiInterval` does, and `inf`, `sup`, `total_duration`, `total_seconds`, `degenerate_points` and `to_pandas` raise their documented error, which names the exact accessor. `str`, `repr` and those errors were python's `ValueError: Exceeds the limit (4300 digits)`; so were the errors for reversed ends, a half-open point, a bad `log` base and `nums_to_interval` (now its `UndefinedOperationError`). These messages shorten a number of more than 100 characters (IV-77).
- docs: what `OutwardMultiInterval` promises for `A ⊆ B` was worded too strongly. `f(A)` lies within `f(B).rounded()`, and within `f(B)` itself when every finite end of every operand is a float or no end of `f(A)` was rounded; exact ends alone are not enough (`sqrt` of `[1/9 + 1/10**30, 1]` and of `[1/9, 1]`). A rounded end counts also where it does not show, because two parts of the image met over it and closed a gap: `10 ** x` of `(-inf, -2) ∪ (-2 + 1/10**30, -1)` is `(0, 1/10)`, and of `(-inf, -2) ∪ (-2, -1)` it is `(0, 1/100) ∪ (1/100, 1/10)`. No result changed (IV-77, IV-89).
- `newton` and `solve` no longer run for ever on int or Fraction ends with no double between them where the zero is irrational or multiple, as `newton(lambda x: x * x - 2, X)` for a Fraction `X` of width 2e-18 around the root: every exact step multiplied the length of the ends, and `max_steps` could not stop it. An end longer than 256 bits is now rounded outward, within the piece, to 128 significant bits (more where `tol` needs them), so no zero is lost. Pieces with float ends, and shorter exact ends, are unchanged (IV-76).
- `newton` and `solve` split a piece by its exponents also where an exact end is below the smallest double or past the largest one. `newton(lambda x: x - Fraction(3, 2), MultiInterval(Fraction(1, 10**400), 16))` gave up with one unproved piece `(1/10**400, 2]`, and now proves the zero (IV-76).
- `newton` and `solve` bisect a piece whose width is past the largest double where a step does not narrow it: `newton(lambda x: x ** 3 - x, MultiInterval(-1.7e308, 1.7e308))` stepped the same piece until `max_steps` and gave it back whole (IV-76).
- the derivative of `x / c`, `c / x`, `reciprocal()` and `rootn(-n)` is right where a square leaves the doubles: `derivative(lambda t: t / 1e-170, 1.0)` is `[1e+170]`, was the empty set; `t / 1e200` gives `[1e-200]`, was `[0.0]`; `1 / t` at 1e-170 gives `[-inf]`, was empty; `OutwardMultiInterval` was right but could be far too wide. A quotient by a constant is differentiated as `u' / c`, so its derivative is an ulp or so tighter, and more for a constant set (`x / MultiInterval(1, 2)` has `[1/2, 1]`, was `[1/4, 2]`); `rootn(-n)` is nearly always a few ulps tighter; other quotients are nearly all unchanged at ordinary magnitudes (IV-76).
- docs: `derivative` encloses `f'` at the points where every op of `f` is differentiable at its argument. Elsewhere it can be missing though `f` is differentiable (`x.cbrt() * x` at 0 gives the empty set); decorations of dac or better on both parts rule that out, except at an isolated point of the input (IV-76).
- `sqr_rev`, `pown_rev`, `cosh_rev`, `mul_rev`, `pow_rev1` and `pow_rev2` of a `MultiInterval` with a float operand keep a solution that lies in `x` beside an int or Fraction end that is no double: it is the double it rounds to, as in the periodic ones (IV-74). `sqr_rev(2.0, MultiInterval(Fraction('1.41421356237309504880'), Fraction('1.41421356237309504881')))` is `[1.4142135623730951]`, was `{}`; where `x` holds no solution it is still `{}`, and a part of `x` with another solution in the result gets no second one. All-float and all-exact operands and `OutwardMultiInterval` are unchanged (IV-75).
- with floats and exact numbers mixed, `cosh`, `sech`, `cos` and `sec` of a `MultiInterval` have no one-double gap between pieces that overlap in `|x|` (for `sec`, pieces with no pole inside), `atan2` none at all between its pairs of pieces, and `pow_rev1` none between rational powers, as `+ - * /` and even powers since IV-72: `cosh` of `MultiInterval.parse('(-1.1, 0]') | MultiInterval(Fraction(1.1) - Fraction(1, 10**20), 9, start_closed=False, end_closed=False)` is one piece, was two with `1.6685185538222564` missing. A gap that turns on pi (pieces a period apart, or a piece of `sec` that holds a pole) or on an irrational power can still show. All-float operands are unchanged and `OutwardMultiInterval` never had it (IV-75).
- `sin_rev`, `cos_rev` and `tan_rev` no longer slow down with how far past the doubles `x` ends: `sin_rev(0.5, MultiInterval(0, 10**10000))` took over 20 s, now about 0.2 s. Same results (IV-75).
- `union`, `intersection`, `difference` and `symmetric_difference` of a `DateTimeInterval` with no finite end (empty, `[-inf, inf]`) refuse a naive and an aware operand together (TypeError), as the operators and the constructor do: `DateTimeInterval().union(naive, aware)` read the second one's clock in the first one's kind, off by the utc offset, silently (IV-78).
- `to_pandas()` of a `DateTimeInterval` never moves an end: pandas reads a datetime whose utc offset has a fraction of a second at times a microsecond off, and such an end is now a `ValueError` that names the way out, `astimezone(datetime.timezone.utc)`. No zone in use has such an offset (IV-78).
- an object array of `TimeDeltaInterval`s times or divided by a `MultiInterval` is elementwise, in either order for `*`, as each element's own operator; was a TypeError (IV-78).
- a piece written as a point of one exact and one float number (`[2, 2.0]`, the exact point 2) keeps the end it shares with another piece exact in `MultiInterval.parse` and `from_pieces`, as `|` does: `MultiInterval.parse('[-4, 2.0] | [2, 2.0]')` is `[-4, 2]`, was `[-4, 2.0]`. Values and flags are unchanged (IV-78).
- `MultiInterval.parse` of text that is only white space is the empty set, as of the empty text; was a `ValueError` (IV-78).
- a bound of a wrong type is a `TypeError` whichever side it is on: beside a nan lower bound, `nums_to_interval(nan, 'a')` and `nums_to_decorated_interval` raised `UndefinedOperationError`, and `MultiInterval(nan, 'a')`, `from_pieces` and a slice `ValueError`; `DateTimeInterval` and `TimeDeltaInterval` did the same beside a `NaT` start (IV-78).
- `size` of a set with float ends has the exact length, rounded once to nearest, also with several pieces or two rays: a running sum rounded at every step, or overflowed. `MultiInterval.parse('[-8.9, 4.3] | [5.1, 5.8] | [7.0, 8.2]').size.length` is `15.1`, was `15.099999999999998`; that of `(-inf, -1e16] | [-9999999999999998.0, 1.0] | [2.0, inf)` is `-3.0`, as with int ends, was `-2.0`; and `(-inf, -1.7e308] | [-1.6e308, 1.6e308] | [1.7e308, inf)` was `inf`. One bounded piece, and exact ends, are unchanged (IV-80).
- `x // 0` and `divmod(x, 0)` of a non-empty `x` no longer add an `EmptySetPropagationWarning` ("floor: the operand is empty") to the `IndeterminateResultWarning` that `/` gives, nor does a divisor that holds only 0 and infinities; an "error" filter for that category raised. Values are unchanged (IV-80).
- `TruthSet` of 1, 0 or a numpy bool holds the python bool: it equalled `TruthSet.TRUE` or `FALSE`, but `bool()` of it was a `TypeError` (IV-80).
- `minimum` and `maximum` give an end that an exact and a float number reach as the exact one, whichever operand comes first (D31): `MultiInterval(1.0).minimum(1)` is `[1]`, was `[1.0]`, while `MultiInterval(1).minimum(1.0)` was `[1]`. An exact end that is not reached lends no type: `[0, 1.0]` and `(1, 2]` give `[0, 1.0]`. The same in `OutwardMultiInterval`, `DecoratedInterval` and `np.minimum`, `maximum`, `fmin`, `fmax`. Values, flags and warnings are unchanged, and sets of many pieces are much faster (100 by 100 pieces: 0.2 ms, was 66 ms) (IV-79).
- `cos` of a `MultiInterval` piece `[-x, x]` with x a float at one end and exact at the other no longer depends on which end is the float: it is the union of what the two halves give, as `cosh` has it. `MultiInterval(-1.0, 1).cos()` is `(0.5403023058681397, 1]`, was `[0.5403023058681398, 1]`, while `MultiInterval(-1, 1.0).cos()` was the former already (IV-79).
- `sin` and `cos` of a piece with an open int or Fraction end where the value is exact (at 0), whose other end's value rounds to the same number, keep the exact type in either order: `cos` over `(0, b)`, b a Fraction just below 2 pi, is `[-1, 1)`, was `[-1, 1.0)`, as over `(-b, 0)` (IV-79).
- with floats and exact numbers mixed, `fma` and `hypot` of a `MultiInterval` no longer leave out the value at a closed end by one double: each end is the outermost of the values at the operands' ends, each rounded by its own rule. `MultiInterval(-3.1, Fraction(-31, 10)).fma(MultiInterval(Fraction(-9, 2), Fraction(-23, 50)), Fraction(1, 10))` starts at `763/500`, was `1.526`, and `MultiInterval(Fraction(-29, 10), 2.9).hypot(Fraction(8, 5))` ends at `3.3120990323358392`, was `3.312099032335839`, which left out `hypot(29/10, 8/5)`. Such calls are also faster (IV-83).
- the same for `%`, `//` and `divmod` (`//` only past 2**53, where an integer may be no double); as before, a single exact number stays that number alone beside python's double of it (`MultiInterval(Fraction(1, 7)) % MultiInterval(2.0, inf)` is `[1/7]`). Mixed `%` takes 10 to 40% longer. And an int or Fraction end of the dividend that is its own remainder stays exact beside an int or Fraction end of the divisor, whatever the other end is: `MultiInterval(Fraction(34, 25), 1.7) % MultiInterval(Fraction(5, 2), 3.0)` is `[34/25, 1.7]`, was `[1.36, 1.7]` (IV-83).
- `cancel_minus`, `cancel_plus` and `//` of a `MultiInterval` with floats and exact numbers mixed keep an end that two exact ends give also where a float end lies within an ulp of it; it could come out as a float. `OutwardMultiInterval` and operands all float or all exact are unchanged in all of these (IV-83).
- with floats and exact numbers mixed, `+`, `-` and `expand` of a `MultiInterval` no longer leave out the value at a closed end by one double, as `fma` and `hypot` above: `MultiInterval(2, 8.3) + MultiInterval(1.2, Fraction(6, 5))` starts at `16/5`, was `3.2`, which left out `2 + 6/5`; `MultiInterval(7, 7.8) - MultiInterval(1.4, Fraction(7, 5))` starts at `5.6`, was `28/5`; `MultiInterval(Fraction(1, 10), 0.1).expand(Fraction(1, 5))` ends at `3/10`, was `0.3`. An end that a float gives is a float also where another piece has an exact end of that same number, and an end is closed only if the exact result's is or a closed end gives it (a large float that absorbed the other operand could close it). A number the exact result leaves out between two pieces stays out unless a float end rounds past it, for `fma` and `hypot` too: `MultiInterval.parse('[-8/5, -3/5) | [0.0, 3.0]')` plus `(8/5, 11/5]` is `(0, 8/5) | (1.6, 5.2]`. Mixed `+` and `-` are up to 2.7 times faster, but up to 1.8 times slower where a float and an exact end lie within a rounding of each other, and mixed `expand` takes 1.1 to 1.5 times as long (2.6 times with such ends); `np.add` and `np.subtract` follow, time sets are always exact and unchanged. `OutwardMultiInterval` and operands all float or all exact are unchanged (IV-84).
- the derivative of `u ** v` with a set or `Dual` exponent is right where the power or `u' / u` leaves the doubles: `derivative(lambda x: x ** MultiInterval(2.0), MultiInterval(1e-170))` is `[2e-170]`, was `[0.0]`, and at 1e-320 `[2e-320]`, was empty. A constant exponent is differentiated as `v u ** (v - 1) u'` and a constant base as `u ** v log u v'`, so `x ** MultiInterval(2)` at 3 has the exact `[6]`, was the float `[6.0]`, and sets are mostly tighter; at `u = 0` an exponent of 1 or more has its one-sided derivative (0, or 1 for the exponent 1), was empty (IV-82).
- the derivative of `asinh`, `acosh`, `atan`, `acot` and `acoth` past about 1e154 no longer squares the argument out of the doubles: `asinh` and `acosh` at 1e200 have `[1e-200]`, was `[0]`, and `newton` proves a simple zero there (IV-82).
- the derivatives of `tanh`, `coth`, `asin`, `acos`, `atanh`, `acoth` and `acosh` no longer cancel: `tanh` at 20.0 has `[1.6993417021166355e-17]`, was `[0.0]`, and `asin` next to 1 lost digits (a relative error of 1e-10 at 0.9999999992804505). `tanh` and `coth` over a set can be an ulp or two wider than before where nothing cancelled (IV-82).
- derivatives of powers and roots at extreme arguments are right to a few ulps: `x ** 0.1` was up to some hundred ulps off (`r - 1` was rounded), `rootn(n)` up to about n ulps from n = 4 on, `x ** n` lost digits where `x ** (n - 1)` is subnormal and n times it is not, and `exp2` and `2 ** x` between 1024 and 1024.5 gave `[inf]` for a derivative below the largest double. `log10` and `log` to a base near the largest double no longer have the exact derivative `[0]`: `log10` at 1.7e308 has `[2.554673422960305e-309]` (IV-82).
- a derivative of zero stays zero where the op's own derivative overflows: `gradient(lambda x, y: x.exp() + y, [MultiInterval(1000.0), MultiInterval(2)])` is `([inf], [1])`, was `([inf], {})` with an IndeterminateResultWarning. A product, quotient or further op of a value that has itself overflowed (`2 * x.exp() + y`) still gives `{}` there. A known limit of the `MultiInterval` class: a derivative that is zero only because it underflowed counts as zero too, so `(1000 + x * 1e-200 * 1e-200).exp()` at 1.0 has the derivative `[0.0]` with no warning, though it is about 2e34; `OutwardMultiInterval` encloses it (IV-82).
- points outside the domain of `log`, `log2`, `log10`, `log1p`, `acosh`, `atanh` and `acoth` give no derivative, as they already did for `sqrt`: `log` at -1 has the empty set, was `[-1]`, and over `[-2, 1]` `[1, inf]`, was `{ [-inf, -1/2] , [1, inf] }`. Decorated, such a derivative is trv, as the value is (IV-82).
- a `derivative`, `gradient`, `jacobian` or `newton` inside the function of another one, or of `solve`, raises the new `NestedDerivativeError`, a `TypeError`, where its own function uses the outer `Dual` (an inner `solve` of several variables was a plain `TypeError`, and is): the outer derivative counted as the inner's. `derivative(lambda x: x * derivative(lambda y: x + y, 1), 1)` was `[2]` for the true 1, and with `x * y` at 3.0 `[4.0]` for 6; `newton` and `solve` could lose zeros, as `newton` over the first function less 3 lost the one at 3. An inner function apart from the outer `Dual` is right, as before; one that returns the outer `Dual` itself has the derivative `[0]`, was the outer's, and `x * 0` is a constant there. A few such uses were right by luck and are an error now (`y * gradient(lambda a, b: a + b + x, [1, 2])[0]`). Two uses are still wrong with no error: `x.value` in the inner function, whose dependence on x is lost, and an outer `Dual` made by hand, `Dual(value, x.derivative)`. `copy.copy` and `copy.deepcopy` of a `Dual` give the `Dual` itself (IV-82, IV-90).
- an aware pandas `Timestamp` whose local year is outside 1 to 9999 is read exactly, as a naive or UTC one is: `DateTimeInterval(pd.Timestamp('9999-12-31 23:30', tz='UTC').tz_convert('Asia/Tokyo'))` is that instant, was pandas' `NotImplementedError`, also in `in`, the operators and `from_pandas()`. An error message that names such a `Timestamp` shows its UTC time, also where one is passed as a number or a flag (IV-86).
- the `ValueError` of `to_pandas()` for an end past its range names the range it converts: years 1 to 9999 for a `Timestamp`, below 2**63 microseconds for a `Timedelta`, and for an end finer than a microsecond 1677 to 2262 and 2**63 nanoseconds. It said "past the range of a pandas Timestamp", which holds more in units `s` and `ms`. Which ends are refused is unchanged; an end at pandas' `NaT` count, -2**63, gives this message too, was an `AssertionError` or a `ValueError` about endpoints (IV-86).
- docs: the README says what works between sets and a pandas `Series` or `DataFrame`, and what to write where an operator does not (IV-86).
- the one-argument functions, `rootn` and `log` to a base of a `MultiInterval` piece with one float and one exact end no longer leave out the value at a closed end by one double: `MultiInterval(Fraction(49, 5), 9.8).sqrt()` is `[3.1304951684997055, 3.130495168499706)`, which holds the root of 49/5, was `[3.1304951684997055]`. It took ends whose results are within a few doubles of each other. Two cases can still miss it: `sin` and `cos` of a piece with one extremum inside, and `asin` and `acos` of a piece that reaches past ±1. Integer powers, `reciprocal` and `abs` never had it; all-float and all-exact operands and `OutwardMultiInterval` are unchanged (IV-85).
- the reverse ops `sqr_rev`, `pown_rev`, `cosh_rev`, `sin_rev`, `cos_rev` and `tan_rev` of a `MultiInterval` piece with one float and one exact end no longer leave out the solution at a closed end by one double: `sqr_rev(MultiInterval(Fraction(4, 5), 0.8), MultiInterval(0, 1))` is `[0.8944271909999159, 0.894427190999916)`, which holds the root of 4/5, was `[0.8944271909999159]`. It took ends whose solutions are within a few doubles of each other; such a call takes about 15 to 40% longer, others the same time. Where `x` ends beside a solution, a part of `x` that already has a solution in the result still gets no second one from outside `x`. Past about 1e16 a periodic op that answers with a hull can still miss it by one double, where the operand has several pieces. `abs_rev`, `mul_rev` and `pown_rev` with the exponent -1 never had it, and `pow_rev1` and `pow_rev2` still round every end when an operand holds a float; all-float and all-exact operands and `OutwardMultiInterval` are unchanged (IV-87).

## 2.1.1 (2026-12-13)

- with floats and exact numbers mixed (IV-62 in 2.1.0), `%` and `divmod` of an exact value that the divisor leaves as it is no longer split it in two: `MultiInterval(Fraction(-1, 3)) % MultiInterval(-inf, -2.0)` is `[-1/3]` again, was `[-1/3, -0.3333333333333333]` (`OutwardMultiInterval`: `[-1/3]`, was `(-0.33333333333333337, -1/3]`); the 2.1.0 install trial found it (IV-69).
- the same rule across the pieces of `%`: a value that both an exact and a float operand end give is exact, one point, not two: `(MultiInterval(Fraction(-5, 2)) | MultiInterval(0.5)) % Fraction(-1, 3)` is `[-1/6]`, was `{[-1/6], [-0.16666666666666666]}` (outward `[-1/6]`, was `(-0.16666666666666669, -0.16666666666666666)`); and an exact point of `cancel_minus`, `cancel_plus` or `hypot` that an exact corner gives at one end stays that exact point (`hypot(Fraction(1, 10**400), MultiInterval(0) | MultiInterval(4.2e-257, 7.0))` starts `[1/10**400]`, was `[0.0, 1/10**400]`; outward was `[1/10**400, 5e-324)`) (IV-69).

## 2.1.0 (2026-12-13)

- `sin`, `cos`, `tan` and `cot` of a set of several pieces, and `x % m` and the remainder of `divmod(x, m)` for an exact scalar `m`, evaluate the cheapest pieces first and stop once the result is the whole range (a piece wider than the period gives it at once): same result and warnings, far faster when a wide piece sits beside pieces with huge ends (IV-47: `sin` 739 ms to 2 ms, `x % 10` 124 ms to 3 ms, measured 2026-12-11). A `PrecisionLimitWarning` whose end the other pieces cover is dropped, even under an "error" filter for it, since it cannot change the result.
- `pow` settles a power of exact operands that stalls at a double tight and silent when the double it straddles is an exact rational power (for y = a/c, d**c is a perfect |a|-th power), comparing x with that root exactly (`(2 + Fraction(1, 2 ** 2000000)) ** 600`, IV-48), instead of giving up with a `PrecisionLimitWarning`; an irrational root still gives up. `log` to a base near 1 no longer stalls (IV-50, f55717c).
- `ieee1788` reductions: a negative value that underflows to zero (`dot([1e-300], [-1e-300])`) is `-0.0` rounded to nearest or up, as 754 keeps the sign of an underflow; an exact zero is unchanged (1788 12.12.12: `-0.0` rounded down, `+0.0` otherwise).
- the package is typed: it ships a `py.typed` marker and every function and method carries type annotations, so a type checker reads the signatures (operands that the library takes by value are annotated `Any`)
- `fma`, `%`, `//`, `divmod`, `hypot`, `cancel_minus` and `cancel_plus` decide each end from the operand ends that give it, as `+ - * /` do (IV-62): with floats and exact numbers mixed, an end that only exact numbers give stays exact instead of being rounded (`OutwardMultiInterval(1.5, 2).fma(1, Fraction(1, 3))` is `(1.8333333333333333, 7/3]`, was `(1.8333333333333333, 2.3333333333333335)`). Results only get tighter, never wider; all-float and all-exact operands are unchanged, and fma still rounds once. `f(A)` is a subset of `f(B)` when `A` is a subset of `B` now holds across types for these ops as it does for `+` (`% 3/7` failed on 1996 of 2000 random cases, now 0; 2026-12-12).
- tests: IEEE 754 binary64 vectors (UCBTest's 4840 correctly rounded add, sub, mul, div and sqrt rows, `tests/ieee754/`) run as degenerate intervals in every rounding direction (IV-67, D-133).
- the reverse functions (`sqr_rev`, `abs_rev`, `mul_rev`, `sin_rev`, ...) are typed to return `DecoratedInterval` when an operand is decorated, else `MultiInterval`, and the public constants are annotated (IV-37)
- warning silencing is thread-safe: a warning the library silences inside one thread (`decorated`, `ieee1788`, `solver.newton`) is no longer hidden from another thread running at the same time (IV-19)

## 2.0.0 (2026-12-10; release candidates 2.0.0rc1, 2.0.0rc2)

v2 is a rewrite of the v1 `Interval` / `MultipleInterval` code around one class, `MultiInterval`: a finite union of
disjoint intervals over the affine extended reals, each piece open or closed at either end. the package is now
`multiinterval`. it has no runtime dependencies (`gmpy2` is an optional speed-up, `numpy` and `pandas` are
optional readers); it needs python 3.12 or later. every operation returns exactly the set of values attained.
what the README calls "what it does" is the full list; what changed from v1:

### stability

what 2.x keeps: the names in `multiinterval.__all__` and the methods and properties of those classes, the
`multiinterval.ieee1788` module, the `MULTIINTERVAL_BACKEND` variable and `backend.name()`, the text `str` prints and
`parse` reads, and the `repr`s that evaluate back. every other module's names (`kernel`, `applicator`, `ops`,
`functions`, `elementary`, `rounding`, ...) are internal and may change in any release. provisional, and free to gain
keyword arguments and fields (return types may widen) in a 2.x: the solver stack (`newton`, `solve`, `Root`,
`RootBox`, `Dual`, `derivative`, `gradient`, `jacobian`) and `allen_matrix()` / `allen_relations()`. raising the
python floor is a minor release. `elementary.EXACT_POWER_LIMIT` and `EXACT_RESULT_LIMIT` are constants, not settings, and
so is the work budget past which a value (a power, or a named function's) that cannot be rounded is given up on. a 2.x keeps the name `PrecisionLimitWarning`
and its guarantee (a directed result is a valid bound at most one ulp loose; a nearest result is within one ulp of the
value). it does not keep the budget's value or unit: which inputs warn, and which double they get, may change, and a 2.x
may return the tight double where 2.0.0 gave up.

### new

* **exact or correctly rounded**: `int` and `Fraction` ends stay exact; float results are correctly rounded by a
  pure-python evaluator, with no libm, so they are the same on every platform. `OutwardMultiInterval` encloses.
* **set algebra**: `| & ^ ~`, `difference()`, `issubset()`, `hull`, `interior`, `size`. v1 raised on `|` between two sets.
* **functions**: `exp`, `log(base)`, the trigonometric, hyperbolic and inverse functions, `sqrt`, `pow` and `pown`
  (`**`), `fma`, `minimum`, `maximum`, `mid`, `wid`, `mig`, and the step functions (`floor`, `ceil`, `round`, `trunc`),
  which return the set of values attained.
* **IEEE 1788**: `DecoratedInterval` and its decorations, the standard's constructors and signals, its reverse
  operations (`mul_rev`, `sqr_rev`, ...) and `cancel_minus`; the test suite runs every vendored 1788 vector; and the
  reductions `sum_`, `sum_abs`, `sum_sqr`, `dot`, always a float, also for int and Fraction operands (D-95).
* **solvers**: automatic differentiation and `solve`, built on the interval operations.
* **time sets**: `DateTimeInterval` and `TimeDeltaInterval` on the v2 class, with `pandas` `Timestamp` and
  `Timedelta` read exactly.
* **relations**: pointwise `< <= > >=` returning a `TruthSet`, Allen relations, `before after adjoins overlaps`.
* **`MultiInterval.parse(str)`**, and a `repr` that evaluates back to the same set.
* **more operators**: `%`, `divmod` and `round(ndigits)` on a set, and `cancel_plus` beside `cancel_minus`.
* **`multiinterval.ieee1788`**: 1788's own binary64 intervals and answers, a thin layer over the library (not a runtime
  mode of `MultiInterval`).
* **backends and numpy**: `pip install multiinterval[fast]` adds an optional gmpy2 backend (`MULTIINTERVAL_BACKEND`,
  `backend.name()`), which computes the same doubles faster (except a value the pure path gives up on with a `PrecisionLimitWarning`, which gmpy2 may give as the tight double, without the warning); numpy scalars, ufuncs and arrays work with sets, though
  numpy is never imported by the library.
* **warnings**: every lossy or surprising step warns with a subclass of `IntervalWarning` (`DomainClippedWarning`,
  `IndeterminateResultWarning`, `HullWarning`, `EmptySetPropagationWarning`, `PowerLimitWarning` and
  `PrecisionLimitWarning`).

### changed from v1

* **immutable and hashable**: `update`, `intersection_update`, `add`, `discard`, `pop`, `remove`, `clear` are gone;
  `Builder` builds incrementally. `==` is structural and does not coerce scalars.
* **construction**: `merge(...)` is `union(*)`, `intersection(*)`, `from_pieces`, `parse`. the k-overlap mode
  (`n_overlaps`) and mixed-input string parsing are gone.
* **names**: `cardinality` is `size` (a `Size(rays, length, points)`), `contiguous_intervals` is `pieces` (or
  iteration), `infimum` / `supremum` are `inf` / `sup` (`inf_closed`, `sup_closed`), `.interval` of a time set is
  `.seconds`, `overlapping` is `[p for p in A if p.overlaps(B)]`.
* **no distance rule**: `merge_adjacent(distance=)` is gone; `expand(d)` is pure.
* **a 0 bound is a bound**: `A[0:5]` no longer reads 0 as missing.
* **the empty set**: `empty in empty` is True, and `repr` works.
* **comparisons** are pointwise (`TruthSet`); `sort_key` is the old structural order.
* **`reciprocal`** splits at zero, with the direction taken from the sign of each piece; **`//`** is the floor of
  the exact quotient, enumerated.
* **`**`** with an integral exponent is 1788's pown, any other real or interval exponent its pow, and `b ** A`
  works; 3-argument `pow` is refused.
* **`<<` and `>>`** raise `TypeError`; multiply or divide by `2 ** n`.
* **time sets**: an empty set is falsy; `DateTimeInterval(None, t)` raises (write `DateTimeInterval(t)`); a slice step
  raises `TypeError`; `TimeDeltaInterval - datetime` and `infimum` / `supremum` of an empty set are dropped (`inf` /
  `sup` raise `ValueError`; `closed_hull` is the empty set).

### removed

* `INFINITY_IS_NOT_FINITE` and `CONSISTENCY_CHECK`; `apply_monotonic_unary_function` and
  `apply_monotonic_binary_function`; `random_multi_interval` (the tests use hypothesis strategies); the public `apply()`.
* the v1 code itself (`interval.py`, `multi_interval.py`, `time_interval.py` as they were): git history has it.

### since 2.0.0rc1

* IV-45: a power of exact operands too close to a double to round, too long to build or irrational (`(2 + Fraction(1, 2 ** 2000000)) ** 600`)
  no longer runs for hours: past a work budget (a count of integer work, about 2**36 units or 17 s on one laptop, never a
  clock) `rounded_pow` gives up and returns the outward double (at most one ulp looser than the tight one, still a valid
  bound; to nearest, the even one of the two doubles around the value, which may not be the nearest) with a new
  `PrecisionLimitWarning`, not ignored by default. `PowerLimitWarning` keeps its meaning and stays ignored.
* IV-46: one work meter for every place the evaluator refines an exact argument until it rounds (the named functions,
  `atan2`, the reverse trigonometric operations, the order of two ends of a piece): a value that needs more than the
  budget (`elementary._WORK_BUDGET`, a private 2**36 units, never a clock or a setting) is given up on with a
  `PrecisionLimitWarning`, as pow's is: a directed bound is the outward neighbouring double (at most one ulp loose,
  `+-inf` only where that is a valid bound at overflow), to nearest the even one of the two around the value, never
  `+-inf` for a finite value; two ends of a piece too close to order give the outer double, closed. before, `sin`, `log`,
  `atan`, `atan2` or a reverse operation of an exact argument within 2**-64000 of a rounding boundary ran 27 s to 74 s,
  and a compare of two such ends 33 s; now each gives up in about 0.3 s to 10 s on this laptop (2026-12-09). the
  message names `MULTIINTERVAL_BACKEND=gmpy2` as the remedy only for a function gmpy2 answers (gmpy2 then gives the tight double at a dyadic argument up to 2**20 bits; atan, acot and atan2 at any rational of that size).
* IV-46: values near a zero, a pole or an extremum are found first, with no rounding loop: `sin`, `tan` and kin at
  |x| <= 2**-1077, the pole functions at 2**-1025, `cos`, `cosh`, `exp`, ... at 2**-60, logs within 2**-1080 of 1,
  `acos` within 2**-2160 of 1, and an `asin` or reverse-operation branch index `k` past 2**1026 or as large as 10**100000, and an `atan2` just off the positive x axis (`m` = 0, a tiny `q` = y/x), answer in under half a second (the asin at k = 10**100000 0.005 s, sin_rev over k up to 10**100000 0.46 s, that atan2 8e-5 s; `docs/evidence/IV-46-wave2-*.md`) where some took over a minute. for an exact trigonometric argument that sits near a multiple of pi/2, even
  millions of bits long, the residual `x - k pi/2` decides a zero, pole or extremum tightly, with no give-up (its cost
  is bounded by the input's length: a tan pole at 4.3e6 bits is tight in about 47 s where it raised `ArithmeticError`).
  elsewhere, results and flags are unchanged.
* IV-46: faster exact arguments, same doubles and flags: pi by Chudnovsky binary splitting, integer floors for the
  period, Newton integer roots, a short bracket for the log of a number near 1 (`floor_over_pi(10**100000)` 8.1 s to
  0.37 s, `cbrt(10**10**6)` 31.8 s to 0.17 s, `cos` over `[-1/3, 1/3 + 2**-64000]` 59.5 s to 1 ms).
* IV-46: a 1788 literal end whose magnitude is a power of ten too long to build (`10**k <= |end| < 10**(k + 1)` with
  `|k| > 1048576`, i.e. past `elementary.EXACT_RESULT_LIMIT` bits; `2**k` with `|k| > 2097152` for a hex end; the
  mantissa's zeros and point counted, so `[0x1<524288 zeros>p-2097153]` is still exactly `1/2`) is no longer built: that
  end is its tightest float enclosure, open, as `M(10) ** e` gives (`[1e100000000]` is `(MAX, inf)`), with a
  `PowerLimitWarning` (ignored by default). before, `[1e3000000]` took seconds and `[1e100000000]` did not end;
  `[1e1048577]` was exact and is now the enclosure. a zero mantissa is `0` at once, a `_com` the enclosure made
  unbounded is `_dac`, and an exponent of any length is read, leading zeros too (it no longer hits python's 4300-digit
  limit: `[1e000...05]` was refused and is `[100000]`). the order of two ends is still decided exactly (equal far ends
  of two kinds, `[0x<5**e>p<e>, 1e<e>]`, are a point, as before, and near ties are ordered by integers up to `5 ** |e|`
  of `EXACT_RESULT_LIMIT` bits plus the hex mantissa's length); only a decimal end against a hex one, one not built,
  within about 2**-8000 of each other and past that size, is refused with `UndefinedOperationError` (too close to
  order). a decimal mantissa, `p` or `q`,
  or the radius of the uncertain form, of more than 4300 digits is still refused (now documented); a hex mantissa of
  any length is still read.
* `Root` and `RootBox` are frozen dataclasses, not named tuples: `interval, unique = root` still unpacks, but indexing,
  `len()`, comparison with a tuple and `isinstance(root, tuple)` are gone.
* `Dual` pickles and copies, and has `==` and `hash` (equal value and derivative).
* `Cut`'s `repr` is `Cut(1, Side.BELOW)` and `TruthSet`'s is `TruthSet.BOTH`, both evaluating back (`print` and `str`
  of a `TruthSet` still give `BOTH`); a `TruthSet` pickles and copies.
* `MultiInterval.degenerate_points` is a `frozenset`.
* `multiinterval.__version__` is the installed package's version (its metadata, so `pyproject.toml`'s).
* `ieee1788`'s reductions follow 1788 12.12.12 where the library keeps one rule: `sum_abs` and `sum_square` of an
  infinity operand are `inf` before NaN, and an exact zero rounded down is `-0.0`.

the full v1 to v2 map, and the audit that every v1 capability is possible in v2 (558 rows, 2026-10-04), are in
`docs/archive/v2/v2-implementation-plan.md` section 4 and `references/v1-parity-2026-10-04/`.
