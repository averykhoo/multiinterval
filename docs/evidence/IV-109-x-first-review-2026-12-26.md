# IV-109: should a to-nearest reverse op meet `x` before it rounds? (review, 2026-12-26)

FROZEN 2026-12-26 (session 2026-12-26e): advice to the owner, not a decision.

An independent opinion for the owner (asked for as "Ask fable"), by a read-only Fable agent. No tracked
file but this one was changed. Scripts and logs: `/tmp/claude-0/s/486800237101/scratchpad/iv109/` (not kept by a
restart). "Ran" means run on this tree at `claude/intelligent-ritchie-rlqc0v`, gmpy2 present; "reasoned" means not run.

## Recommendation

**Option 1, `x` first then round, built as a removal only.** Confidence about 65%: both rules are coherent, and the
cost named below is real.

The rule, in one sentence: **to nearest, a reverse op is the rounding of the solutions that lie in `x`; a float `x`
is the exact numbers it holds, like every other operand.** What changes in the code is small: at a closed end of `x`
that is a double `d`, the result holds `d` only if a solution in `x` rounds to `d`. Nothing is added, D-26's points
stay as they are (the `[-inf]` case, IV-75 item 1 closed unchanged), and nothing changes inside `x`.

Why, in order of weight:

1. **It finishes the owner's own ruling.** D-26, owner, 2026-09-30: "(a) `x` meets the preimage before the rounding,
   1788's order". D-77: "chosen (owner): 1788's order in the reverse ops, python's rounding kept". The README has said
   so since then (line 393, and the departures row "`x` first, then round to nearest"). The build honoured half of it:
   `_keep_squeezed` adds what round-first lost and never removes what round-first invented.
2. **Emptiness becomes exact in both directions.** D-26 gave "the exact answer is not empty, so the result is not".
   Option 1 gives the converse. `tests/test_reverse.py::test_float_operands` already asserts the first
   (`if exact: assert nearest`); the second is as easy to test. Today 3000 of 9000 random `mul_rev(b, c, point)`
   calls answer a point though no exact solution is in `x` (ran, A below).
3. **`x` is today the one operand not read as the exact set it is.** Today's set is (reasoned, and it fits every
   output below) `round({t a solution : t in x, or t rounds to a double of x})`: `x` is silently widened by half a
   double at each closed end. A user can say it, but it is a second reading of a float that nothing else in the
   library uses (D-174: "== compares sets").
4. **Round-first is already spelled `op_rev(c) & x`; `x`-first has no other spelling to nearest.**
   `sqr_rev(2.0) & M(math.sqrt(2))` is `[1.4142135623730951]` (ran). So option 1 takes nothing away for good.
5. D-175's instinct ("if the rounding rule is leaving out solutions then it's probably the wrong rule") is that the
   exact set decides what is in. IV-106 uses it to add a double; this uses it to drop one.

**The strongest argument against** (it is why this is 65% and not 90%): with a float point `c` and a point `x`, an
exact solution almost never exists (0 of 9000, ran), so the check a python-float user writes first,
`sqr_rev(2.0, math.sqrt(2))` or `mul_rev(10.0, 1.0, 0.1)`, goes from the point to `{}` always, in a minor release,
while the forward op still says `M(0.1) * 10.0` is `[1.0]`. Today that check answers "is `x` the double nearest a
solution", a useful question. Two things weaken it: today's rule does not give the float answer either (B below:
282 of 3000 `mul_rev(b, b*t, t)` are `{}` today, `cosh_rev(math.cosh(1.0), 1.0)` is `{}` today, and
`M(math.sqrt(2)) ** 2` is `[2.0000000000000004]`, so forward already says that double is no root of 2); and the
int/Fraction and outward calls with the same numbers already answer `{}`.

**What option 1 does not do:** it does not remove far-out answers from an interval `x`.
`sin_rev(0.5, M(1e300, nextafter(1e300, inf)))` is both doubles before and after (ran): solutions in `x` do round to
them. Only a point `x`, or the last double of an `x`, changes. Say so in the README, with the far-out sentence C1 asks for.

**Option 2** (keep the code, correct the README) is the fallback, not a mistake: it needs the sentence of item 3 in
the README, the departures row reworded, an amendment on D-77, and a far-out note. No code, no breakage.

**Option 3, looked for and not found.** "Keep a double of `x` iff the class's own forward value of it is in `c`"
removes `sin_rev(0.5, 1e300)` and keeps `mul_rev(3.0, 1.0, 1/3)`, but drops `sqr_rev(2.0, math.sqrt(2))` and
`cos_rev(0.0, math.pi/2)` (forward: `[2.0000000000000004]`, `[6.123233995736766e-17]`, ran), can keep two or three
doubles for one solution, and cannot hold inside an interval `x` without changing every result. A conditioning or
tolerance rule ("near enough") computes no set anyone can state. Reasoned, not prototyped.

## With IV-106

Independent, and they can be built separately in either order. IV-106 closes an open rounded end whose double is in
the exact set; its prototype already takes that set as (outward preimage ∩ `x`), which is option 1's reading. IV-106
only adds doubles that are solutions in `x`; IV-109 only removes end points that no solution in `x` rounds to; a
double in the exact set rounds to itself, so neither undoes the other (reasoned). Under option 2 IV-106 is unchanged.
Both edit `reverse._nearest_or_outward` and the oracle of `tests/test_mixed_reverse_ends.py`, so one agent or in
sequence, never side by side. Not run: the two prototypes together.

## Evidence: before and after (ran; `after` is prototype `protoX.py`, `protoX2.py` agrees but for the marked row)

    d3 = 1/3 (below 1/3); r2 = math.sqrt(2) (above sqrt 2); q = a Fraction between d3 and 1/3
    call                                          today                      x first
    sin_rev(0.5, 1e300)                           [1e+300]                   {}
    sin_rev(M(-0.9, -0.8), 1e300)                 [1e+300]                   [1e+300]     sin(1e300) = -0.818
    sin_rev(0.5, M(1e299, 1e300))                 [1e+299, 1e+300]           same
    mul_rev(3.0, 1.0, d3)                         [0.3333333333333333]       {}
    mul_rev(10.0, 1.0, 0.1)                       [0.1]                      {}
    sqr_rev(2.0, r2)                              [1.4142135623730951]       {}
    cos_rev(0.0, math.pi/2)                       [1.5707963267948966]       {}           so tan_rev(1.0, math.atan(1.0)), pow_rev1(2.0, 2.0, r2)
    mul_rev(4.0, 1.0, 0.25), sqr_rev(4.0, 2.0)    [0.25], [2.0]              same
    mul_rev(10, (1, 2), 0.1)                      [0.1]                      same         D-26's example
    mul_rev(3.0, M(0.9, 1.1), d3)                 [0.3333333333333333]       same         an interval c
    mul_rev(3.0, 1.0, M(0.0, d3))                 [0.3333333333333333]       {}           1/3 is above x
    mul_rev(3.0, 1.0, M(d3, 1.0))                 [0.3333333333333333]       same         1/3 is in x
    mul_rev(3.0, 1.0, (d3, 1.0])                  [0.3333333333333333]       same         D-26: leaves x
    sqr_rev(2.0, M(r2, 2.0))                      [1.4142135623730951]       {}
    mul_rev(3.0, 1.0, M(0, q))                    [0.3333333333333333]       {} (protoX); protoX2 leaves it
    pown_rev((-2.2e-309, 0), -1, (-inf, -2))      [-inf]                     same         D-26's first case
    already {} today: mul_rev(3, 1, d3), sqr_rev(2, r2), cos_rev(0, math.pi/2), sin_rev(Fraction(1, 2), 1e300),
    the outward class for each, sin_rev(0.5, 1e10), sin_rev(0.5, 10**20 + 1), cosh_rev(math.cosh(1.0), 1.0)

`rand.py` (ran, seed 109, Fractions as the oracle, 3000 draws each):

    A mul_rev(b, c, point at or beside fl(c/b)): 9000 calls; exact set never non-empty; today 3000 non-empty; proto 0
    A sqr_rev(c, point at or beside t): 9000 calls; exact never; today 1980; proto 0
    B python says b*t == c: today's mul_rev(b, c, t) is {} in 282 of 3000; t*t == c: sqr_rev(c, t) {} in 0 of 3000
    C mul_rev(b, c, x ending at fl(c/b)), four shapes of x: 12000 calls, 3000 change; proto empty iff exact empty, 0 wrong
    D mul_rev(b, [c1, c2], [x1, x2]), ends beside the solutions' ends: 3000 calls, 551 change, proto always a subset of
      today's; exact empty 1097, proto empty 1097 (0 mismatches), today empty 546

## Evidence: the suite under the prototype (ran)

`python -m pytest -q -p no:cacheprovider -p protoX2 -n 4 --dist worksteal` (default profile, README and module doctests
included): **16 failed, 38222 passed, 194 s, exit 1.** `protoX` (wider): 16 failed, 38222 passed, exit 1.

* `tests/test_mixed_reverse_ends.py`: 15 (`test_against_mpfr[sin|cos|tan]`, ten of
  `test_against_mpfr_in_an_x_with_ends_beside_a_solution[...]`, `test_the_examples_against_mpfr[sin|tan]`). One shared
  oracle, `_check`, asserts (round-first answer ∩ x) ⊆ result. Example: `abs_rev((0.14285714285714285, 1/7], x)` for
  `x = [-0.14285714285714285, inf]` is expected to hold `[-0.14285714285714285]`, whose solutions are all below `x`.
* `tests/test_far_hull_ends.py::test_the_hull_against_mpfr[tan]`: 1. `tan_rev(1.0, [-2**52, -2**52 + 7000])` starts at
  `-4503599627370493.5` under the prototype, at `x`'s end `-2**52` today (a solution below `x` rounds onto it).
* README doctests, every module doctest and `tests/test_reverse.py` pass unchanged under `protoX2`. Under `protoX`
  `test_reverse.py::test_trig_rev_union_and_x` (`rev(C, X) == rev(C, BOX) & X`) fails on an exact `c` with a Fraction
  end of `x` inside an enclosure's slack: that is exact operands, outside this question; leave it out of the build.
* Which hypothesis tests fail varies by draw (the two runs differ in ids); the fuzz profile may find more.

Docs that change with option 1: `multiinterval/reverse.py` module docstring ("**then** the intersection with `x`,
after the rounding") and `_keep_squeezed`'s; one README sentence with a point-`x` example and the `& x` spelling; a
CHANGELOG upgrade note. The README's rule and D-77 stand as written. IV-106 alone changed 115 tests in 8 files.

## Cost (ran for time, reasoned for work)

The prototype recomputes the outward pass: `mul_rev(3.0, 1.0, 1/3)` 151 to 261 us, `sin_rev(0.5, M(0.0, 100.0))` 5.3
to 8.1 ms. A build needs no extra pass: `_keep_squeezed` already computes (outward preimage ∩ `x`) whenever `x` is
given, so the real cost should be near zero; beside an int or Fraction end, one `solves` call, as today. Work: about
20 lines in `_nearest_or_outward`, the far hull's ends (`_periodic_hull`, `_to_own_ends`: an end of the hull is the
rounding of the first solution in `x`), the oracle of two test files, new tests of the converse.

## Not checked

* The fuzz profile (x10), the pure-python backend, macOS, the decorated wrappers, `pow_rev1`/`pow_rev2` beyond three
  calls, `atan2`. No independent MPFR oracle for the periodic ops under the prototype.
* The prototype is a filter on today's result, not the build. Known gap (reasoned): where two piece-ends of the exact
  preimage fall in one gap between doubles at an end of `x`, it can keep a double only a solution outside `x` rounds to.
* IEEE 1788's order is taken from D-26 and D-77 and the README's table, not re-read in the standard. 1788 only
  constrains an enclosure, so it does not bind the to-nearest class either way.
* Who calls a reverse op with a point `x` in real code: no users were looked at. The argument against rests on it.

## Open calls

1. An int or Fraction end of `x` that is no double: `mul_rev(3.0, 1.0, M(0, q))` holds the double 1/3 today though
   1/3 is above `x`. Include it (`solves` can decide it; consistent) or leave it (smaller build)? I would include it.
2. Exact operands, an end of `x` inside an irrational end's enclosure (the `tan` case above): a different rule
   (enclosure slack, not rounding). I would not touch it under IV-109.
3. 2.3.0 or a major: the README has promised this order since 2026-09-30, so it reads as a fix, but point-`x` round
   trips that work today return `{}`. The owner's call; a loud upgrade note either way.
