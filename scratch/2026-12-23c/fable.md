# Fable's recommendations, 2026-12-23c (written as I go; read-only on the repo)

Read so far: charter, HANDOFF, IV-72/81/75/15/88 with logs, D-134, D-150, D-116, D-26, D-152, D-29, D-32,
D-128, D-144, D-138, D-31, D-155, rerank-verify.md (facts only). NOT read: rerank.md, session logs.

## Whose rule is in the way
- IV-72: D-134 item 1 ("all-float operands keep the old path bit for bit") is an AGENT's call
  (claude-opus-5-5), PROVISIONAL. D-150 item 3 and D-144 item 1 repeat it; agents, PROVISIONAL. No owner words.
- IV-81: D-116 is the OWNER's (ACCEPTED): "Closed and warn is fine but when would it be open?". It rules what
  to do when compare gives up, not that the case must stay reachable. D-155 (agent, PROVISIONAL) left sin/cos.
- IV-75.1: D-26 is the OWNER's (option (a), BUILT). The "only when nothing else of that part of x is in the
  result" limit is the implementation's and D-152 item 3's reading (agent, PROVISIONAL), not owner words.
- IV-15: no rule; "never asked". RootBox is public. D-149 (agent, PROVISIONAL) kept the output form.
- IV-88: no rule in the way. The CHANGELOG names the limit.
- Release: charter mandate (owner): CORE-MATH full check manual, ask at end of a session that changed the
  scalar evaluator. D-93 (owner): installed trial at every publish.

## Q1. IV-72: all-float + - * / % to nearest: fill the false gaps?  YES. Confidence: high (about 85%).

Run on the current tree (c097878 + records; scripts in the scratchpad, fable/q1*.py):
- `(-1e-20, 1.0) + {0.0, 1.0}` = `{ (-1e-20, 1.0) , (1.0, 2.0) }`; outward gives `(-1e-20, 2.0)`. 0.0 is in the first
  operand, 1.0 in the second, and python's `0.0 + 1.0` = 1.0 is not in the result. `[1.0]` (= {0.0} + {1.0}) is not
  a subset of the result of the larger operands: the nearest class is not isotone here today.
- It does not take odd numbers. One-decimal operands: `[-3.2, 0.3) + {(-2.5, 4.4], (7.9, 9.6]}` =
  `{ (-5.7, 4.7) , (4.7, 9.9) }` (exact: one piece; 0.3 + 4.4 and 7.9 - 3.2 are different reals with one double).
- 6000 random all-float pairs of sets of 1 to 3 pieces, one-decimal ends: false gaps in 5-7 calls of `+`, 3-4 of
  `-`, 3-5 of `*`, 0-3 of `/`, 0-2 of `%` (about 0.05 to 0.1% of calls); adversarial ends (1e-20, 1 +- ulp): 17 of 4000
  for `+`. A one-piece op one-piece `+ - *` has one box and cannot have it (`%` and `/` across 0 can).
- In every false gap found (62 of 62) the missing double lies strictly INSIDE a piece of the exact result. Argument
  that this is always so: two boxes of one exact piece overlap, so box 1's end >= box 2's start, rounding is
  monotone, so the rounded ends cross or meet; a gap shows only when both round to one double d and both are open;
  and d is inside whichever box does not lie wholly on one side of it (a box wholly on one side is squeezed to the
  closed point [d]). So a false gap is always exactly one double wide, and that double is always a true member.
- For comparison, a true gap stays: `(0.0, 1.0) + {0.0, 1.0}` = `{(0.0, 1.0), (1.0, 2.0)}` is exact.

Rule: D-150's local repair, with all-float operands no longer exempt: the union of the rounded boxes as today,
then result pieces that hold boxes of one piece of the exact result become one piece, outer ends and flags as they
were. NOT "union, then round" (D-144 item 2 tried it: it moves ends and loses python's own answers).
With all-float operands this can only ADD doubles (D-150 item 2's lost double needs an exact operand), each one a
member of the exact result. Apply it in the same release to everything that got the mixed fill (even powers,
expand, cosh/sech/cos/sec, atan2, pow_rev1, mul_rev), so the rule is one sentence: "to nearest, a gap shows only
where the exact result has one" (except the pi / irrational-power gaps D-152 item 2 leaves).

Cost:
- released behaviour: 2.0.0-2.1.1 results change in the rare calls above, only by gaining one double between two
  pieces (two pieces become one). The CHANGELOG already names the gap as a known limit. No flag, no end, no type
  changes elsewhere. Pins that hold such a gap must be found and changed (I did not count them).
- isotonicity: not promised for the nearest class (D-29 is about outward); today's gap breaks it, the fill repairs
  that instance and cannot add one (the larger operands' exact piece holds d inside too, so it is filled there too).
  It stays broken for one box: `(-1e-20, 1.0) + 1.0` = `(1.0, 2.0)` leaves out `0.0 + 1.0`, because an open end
  that rounding moves inward stays open (`rounding.round_piece`: "conservative, not a promise"). That is a
  different, far larger question (about half of all rounded open ends would flip to closed); not part of this.
- speed: the test "do two result ends share a double" is one pass over the pieces. Only calls with such a pair
  re-evaluate boxes exactly (D-150: up to 2.7x on those). Watch `/` by a set that straddles 0: its result
  `{[-inf, 0.0), (0.0, inf]}` is such a pair on every call, a true gap; make sure that case exits early. Measure.
- agreement with python floats: better. Nothing is removed; what is added is in the exact result, and in the examples
  it is python's own answer.

Against: all-float is the path everyone uses, "bit for bit since 2.0" is a simple promise, the hole is one double,
and the fix does not buy a clean guarantee ("every attained double is in the result") since the one-box case
above remains. For: the gap makes the answer depend on how the operand happens to be cut into pieces, which is not
a property of the set, and mixed operands already behave the other way (D-150), so today `(0.0, 1.0) + {0, 1-1e-20}`
is one piece and its all-float twin is two.
Would change my mind: the owner sees the nearest class as "python's floats at the ends, nothing more"; or a fuzz run
finds the all-float fill losing a value or changing anything but merging two pieces; or a measurable slowdown on
ordinary calls (more than a few percent on one-piece operands).

## Q2. IV-81: sin/cos of a piece with one float and one exact end: keep the outer of the two end values?  YES.
Confidence: fairly high (about 80%).

Run on the current tree (fable/q2.py):
- `M(-0.3, Fraction(3,10)).cos()` = `(0.955336489125606, 1]`; `M(-0.3).cos()` = `[0.955336489125606]`: the double
  python gives for the closed float end is left out. The true image is `(cos(3/10), 1]`, and that double is just
  below cos(3/10): so nothing TRUE is lost here, what is lost is the float end's own rounded value.
- `M(-1.0, 1 - 10**-30).cos()` = `[0.5403023058681398, 1]`; `M(1 - 10**-30).cos()` = `(0.5403023058681397,
  0.5403023058681398)`: the enclosure of f at the closed exact end is outside the result. (cos 1.0 is
  0.54030230586813971740..., so its nearest double lies ABOVE it; the nearest class leaves out the true cos(1.0) too.
  "Loses a true value" is the nearest class's nature; what is new is that the piece disagrees with its own end.)
- The D-116 corner today: `M(-1.0, 1 + Fraction(1, 2**200000)).cos()` takes 6.9 s, warns, and gives
  `[0.5403023058681397, 1]`, closed. With 2**-3000 it takes 42 ms and gives `(0.5403023058681397, 1]`. Under the
  fix both are the second answer at once, without a warning: the fix's answer in the corner is the right one,
  tighter than "closed and warn", and thousands of times faster.

Why yes:
1. It is the rule the rest of the library already has: D-155 (every monotone function, rootn, log), IV-83 (fma,
   hypot, + -, %), IV-79 (cos of [-x, x]), cosh: "a mixed piece holds f at each of its closed ends, each rounded by
   its own rule". sin and cos with one extremum inside were left out for one reason only: the six tests.
2. The owner's words in D-116 ("Closed and warn is fine but when would it be open?") rule what to do when the
   comparison cannot be finished. They do not ask that it be reachable. The fix removes the need to compare, which
   is the better answer to the owner's own question: the end is open exactly when the exact end gives it and is
   irrational there. OQ-5 in the same record ("No give up is good") points the same way.
3. The result stays inside the closure of the outward class's result (the float end's nearest value is never below
   its own rounding down), so it claims nothing the enclosing class does not.
4. Faster (item: 185 to 133 us; the corner: seconds to microseconds), one warning site fewer.

Cost: where the exact end is strictly inside (the float end is the true extreme), the result is one double wider
than today, open: `M(-1.0, 1 - 10**-30).cos()` becomes `(0.5403023058681397, 1]`. Also where that exact end is OPEN,
which D-155 item 1 would not widen for a monotone function ("an open end gets nothing of its own"); telling the two
cases apart needs the comparison back, so accept it. And where the two doubles are equal the end becomes closed
if either is: `M(0, 2*math.pi, start_closed=False).cos()` becomes `[-1, 1.0]`, a float 1.0 that is python's
cos(2 pi as a double), though the true image is `[-1, 1)`; by D-32 a float end claims no exactness, so that is in rule.
The six tests: keep D-116 pinned where it is still reached (cot already has such a test; sec and csc by D-155
item 3) and rewrite the sin ones to pin the new silent answer.

Against: it gives up the tightest answer in cases where the comparison would have succeeded cheaply (most of
them), for a rule that is only uniform. And D-155 itself is an agent's PROVISIONAL call: if the owner rejects
"holds f at both closed ends", this falls with it.
Would change my mind: the owner prefers "nearest = the true image, ends rounded to nearest" over "holds each
end's own value" (then example 1 is right as it is and only example 2's kind is a fault); or the fix's
94,212-call comparison does not reproduce.
Follow-up to tell the owner, not to build unasked: the same rule in sec/csc/cot would make D-116 OQ-2 dead
everywhere; and the all-float twin (`M(0.0, 2 pi].cos()` = `[-1, 1.0)`, leaves out python's cos(2 pi) = 1.0)
should follow Q1's answer: if all-float results may change, close it.

## Q3. IV-75 item 1: also return the double a solution rounds to when x does not hold it and that part of x
## already has a solution in the result?  YES, but worded more narrowly than the item. Confidence: moderate (65%).

Run on the current tree (fable/q3.py, q3b.py):
- `sin_rev(0.5, M(10**20+1, 10**20+16383))` = `{[1e+20], [1.0000000000000002e+20]}`;
  `sin_rev(0.5, M(10**20, 10**20+16383))` = `[100000000000000000000]`: a larger x, a smaller answer.
- `sin_rev(0.5, M(2**1024, 2**1024+50))` = `[inf]`, but the larger `sin_rev(0.5, M(1e308, 10**400))` =
  `[1e+308, 1.7976931348623157e+308]`, no inf, x closed or open at 10**400. The forward ops say
  `M(1e308, 10**400) + 0.0` = `[1e+308, inf]`: a finite real past the largest double is `inf` to nearest.
- `sqr_rev(M(0.0, 100.0), (1.0, 2.0))` = `(1.0, 2.0)`; `sqr_rev([2, 2.0000000000000004], (1.4142135623730951, 2])` =
  `[1.4142135623730951]` (D-26's own case); with c = `[2, 2.5]` it is `(1.4142135623730951, 1.58...]`, open.

Whose rule: D-26 is the owner's choice of option (a), "x meets the preimage before the rounding, 1788's order". The
record is a table row in an agent's wording; no verbatim owner sentence says "only where nothing else of that part
of x is in the result". That limit is `_keep_squeezed`'s test ("a piece of the enclosure the rounded result does not
meet"), a shortcut for finding lost parts, and D-152 item 3's reading of it (agent, PROVISIONAL). So this completes
D-26 (a); it does not overturn it. The five pins were written to the implementation, not to an owner's word.

The rule to build, in one sentence: "to nearest, a reverse op's result is the exact answer (preimage within x)
rounded piece by piece as every nearest result is: ends to nearest, flags kept, and a WHOLE piece of the exact
answer that lands on one double is that double, whatever else is in the result." Two consequences to accept:
- far out, where several solutions lie between two neighbouring doubles, both doubles appear when solutions round to
  both (the first example becomes two points for both x);
- an x that ends at a finite number past the largest double gets `inf` when it holds solutions past it (the five
  pins change), as the forward ops and the `2**1024` example already have it. An x that is unbounded and open at
  `inf` keeps its open `inf` under a hull (the hull's end is a limit, not a solution).
What must NOT be built is the item's looser wording, "the double for every part": a solution interval that x cuts
at an open end has reals that round onto that excluded end, and adding it would close every such end
(`sqr_rev([0.0, 100.0], (1.0, 2.0))` would become `[1.0, 2.0]`). Only whole pieces of the exact answer squeeze.

Against: `inf` in the answer of `sin_rev` for an x without `inf`, and results that leave x more often, look wrong
to a reader (sin has no value at inf); the README says the excluded end is the exception; the defect is far out
(doubles more than a period apart, or x ending between doubles) and RISK-23 already names it; the outward class is
right. It is a small gain for a subtle change in a file that has had many fixes this month.
Would change my mind: the owner wants a reverse op's result to stay inside x apart from D-26's one documented
point (then keep it and say so in D-26); or telling "whole piece" from "part of a cut piece" proves to need an
exact count of solutions between two doubles that is not cheap (then leave it at LATER with the risk row).
Priority: after Q1 and Q2 and IV-88; it need not hold a release.

## Q4. IV-15: a whole curve of zeros: one box per connected unproved region, or many small boxes?
## KEEP THE MANY BOXES; do not hull. Confidence: fairly high (75%).

Run on the current tree (fable/q4.py), x^2 + y^2 = 1 given twice, on [-2, 2]^2:
- tol 0.1: 116 boxes in 3.7 s (12 of them exact points proved unique, such as rational points of the circle);
  tol 0.01: 872 boxes, 26.5 s; all boxes form ONE connected region.
- default tol 1e-10 cannot finish: with max_steps cut to 1500 it took 17.6 s and gave 670 boxes of widths from 0 to
  4.0 (what was left on the stack). At the default 10,000 steps that is about two minutes and thousands of boxes.
- an isolated singular zero is not the problem: `((x-1)^2 + y^2, y)` and `(x^2 - y, y)` each give one box.

Whose rule: nobody's; "never asked" (the old handoff bullet). RootBox and solve are "provisional" in the README's
stability section (free to gain fields), so either answer is allowed in a 2.x.

Why keep:
1. One box per connected region is, for the circle, the box [-1, 1]^2: nearly the input. The 872 boxes at tol 0.01
   ARE the enclosure of the curve to that width. Hulling throws the answer away, and saves no time, because the
   region is only known to be connected after it has been bisected down.
2. The charter's G-1 says "pieces split rather than hull"; the library hulls in one place only, past D-12's
   1000-piece cap, and then says so with a HullWarning.
3. Soundness is the same either way; this is only about form.
What I would add, small and compatible: a way to see which boxes belong together (a `region` number on RootBox, or
a helper that groups boxes that touch), so "one curve" can be told from "40 separate unproved zeros" and anyone who
wants the hull takes it in one line. And, only if the owner wants the output bounded: D-12's rule carried over, past
1000 unproved boxes give the hull of each connected region with a HullWarning. That is the one form of "one box per
region" I would support, because the library already does exactly that for sets.
The real cost of a continuum is time at the default tol (minutes), not the number of boxes; neither form fixes it.
A doc line would: "a system with a curve of zeros runs to max_steps; raise tol or lower max_steps".

Against: hundreds of boxes for what is usually a mistake (dependent equations) is noise, and a user would rather be
told "one unproved region" than read 872 rows.
Would change my mind: the owner sees `solve` as a finder of isolated zeros only and a continuum as a case to
report, not to trace: then take the capped hull with a warning (above), with a cap far below 1000.

## Q5. IV-88: build it now?  YES. Confidence: high (85%) on building, moderate on "three branches" as the fix.

Not rerun by me (the verifier's rerank-verify.md reran both repros on this tree and at v2.1.1; I read
`reverse._periodic_hull`). No rule is in the way and no owner answer is needed.
Why now: it is the one item where a TRUE solution is left out: x's closed end is a double, its sine is well inside
c (checked by the verifier at 80 digits and with flint), and the result is open there. Under a HullWarning the
result may be wide, but a hull that leaves out a solution is not a hull. Old (2.1.1 has it), small, local.

Scope:
- `_periodic_hull` only, so sin_rev, cos_rev, tan_rev, to nearest, with floats and exact numbers mixed. Both
  forms: the item's (several pieces in c, exact end of x between doubles) and the verifier's (one piece in c with an
  open end, a closed FLOAT end of x). Amend the title and brief first: they are too narrow.
- All-float, all-exact and outward results must come out bit for bit as before (the verifier's prototype: 0 of 8838
  all-float calls changed); if one changes, stop and look, do not fold it in.
- Remove the CHANGELOG sentence that names the limit.
- On the fix itself: "the union of the first three branches" is measured, not argued. Far out a great many
  branches round onto one double (2**942 at 1e300), so the builder must write down why three is enough, or use
  the direct test instead: an end double d of the hull that x holds is closed iff a solution in x rounds to d,
  which `_keep_squeezed`'s `solves` already answers exactly. That second form is the same rule as Q3 ("ask whether
  a solution rounds to this double" instead of "take what the first branch gave"), so building it that way makes
  Q3 nearly free later. IV-74, IV-75, IV-87 and IV-88 were each found by the verifier of the one before: a sign the
  walk needs its rule stated, not another patch.

Test oracle (independent of the library; python-flint is the owner's oracle, D-14):
1. For random far-out calls (1e16 to 1e300 and past the largest double; three functions; c with one and several
   pieces, open and closed ends; x ends float and exact, closed and open): for every closed end e of x, arb decides
   whether f(e) is in c (skip where the ball straddles an end of c); if it is, the double e rounds to must be in the
   result. For every end of the result that is closed: some solution must round to it (no end closed for nothing).
2. Never narrower: new result contains the old one; never wider than the outward class's result closed up.
3. Differential: all-float, all-exact, outward identical to the commit before, at least 100,000 calls, two seeds.
4. Both repros pinned as examples in the fuzz property; and the check seen to fail with the old first-branch code
   (the sabotage rule).

Against: one double, far out, under a warning that already says "wider than tightest"; reverse.py has been
patched four times this month.
Would change my mind: nothing on whether; on how, a proof that three branches suffice would settle the choice.

## Q6. Release.  2.2.0, after IV-88, and after Q1 and Q2 if the owner says yes to them now; do not wait for
## Q3 or Q4. CORE-MATH: not now; once, on the final code, before the tag. Confidence: fairly high (75%).

Facts checked on this tree:
- `pyproject.toml` says 2.1.1; 106 commits and about 2,300 changed library lines since v2.1.1; the Unreleased
  section has about 50 entries, among them real faults: `sum_(..., rounding='up')` below its operand (IV-73),
  sin_rev and newton that never return (IV-74, IV-76), wrong derivatives (IV-82).
- The README's stability section says "raising the python floor is a minor release", and Unreleased raises it to
  3.12.5. So the number is at least 2.2.0. Nothing public is removed or renamed, so not 3.0. If Q1 goes in it is
  still 2.2.0: it changes all-float results, but toward what the README already describes, and only by one double
  between two pieces; say it first in the CHANGELOG.
- CORE-MATH: `tools/coremath.py status` says the evaluator changed (8 commits, 4 files: applicator, cuts, fmt,
  kernel). But `elementary.py`, `rounding.py`, `backend.py`, `_gmpy2.py` and `errors.py` are byte for byte what they
  were at `7baff96`, the last clean check (2026-12-12); `elementary.py` uses nothing of kernel, cuts or fmt, and of
  applicator only `warn`, which the 12-line diff of applicator.py does not touch. The check calls
  `elementary.rounded`, `rounded_pow`, `rounded_angle` on Fractions. So a run today would test the same code that
  was clean eleven days ago. The tool's rule (anything the file imports, transitively) is wider than what runs.

Recommendation:
1. Order: IV-88 now. If the owner says yes to Q1 and Q2 in this round, build both before the release: the
   Unreleased text says five times "all-float operands are unchanged and can still show such a gap", and shipping
   that sentence in 2.2.0 to reverse it in 2.3.0 is churn in the one path everybody uses. If the owner wants time on
   Q1 or Q2, do not hold the release for them: ship 2.2.0 after IV-88.
2. Before the tag, the owner reads the PROVISIONAL decisions that changed results (D-138, D-144, D-149, D-150,
   D-152, D-155, D-134 item 2): a commit is cheap to undo, a published result is not, and this release would
   publish about a dozen agent calls nobody has reviewed.
3. Before the tag, run `tools/installed_trial.sh` against the wheel built from the clean tree, in a scratch env:
   2.1.0's fault was found by the install trial after it was public and cost 2.1.1 the same day. Then tag, then
   D-93's trial from the index as always.
4. CORE-MATH full check: not now. Run it once on the commit that is to be tagged, after the last change to any file
   of the tool's list (Q1 may touch applicator or kernel), in the background beside the branch's fuzz. On the
   evidence above it is not needed at all for this release; I would still run it once, because it costs only
   machine time (about 75 min), the owner's own "done" test for 2.0.0 was a clean check on the shipped evaluator,
   and the mandate leaves the call to the owner. Separately, a small tool task: let `status` say when only
   files that the check does not execute have changed.
5. ci and fuzz green on the release commit (master's `b8524f2` was red in fuzz from a wrong test oracle, since
   fixed), as the push rules say.

Against releasing soon: "no hurry" and zero users; every publish costs a trial; more fixes are still landing weekly
(a 2.2.1 is likely either way). Against waiting: 2.1.1 has known wrong answers that master has fixed, and the batch
only grows harder to trial.
Would change my mind: the owner prefers to review the provisional decisions at leisure (then wait; nothing is
lost); or the pre-tag trial finds a fault (fix first).

## Where I differ from the other agents (read only after the above was written: rerank.md, session log closes)
- IV-75 item 1: the ranking agent's "recommended answer is to leave D-26 as is", and "D-26 ... the owner's own".
  I say build it, in the narrow "whole piece" wording, at low priority: the limit is the implementation's, not the
  owner's words, and it is the same family as IV-88 (the verifier's note says the same about whose rule it is).
- IV-72: rerank.md calls it "the largest hole left". It is exactly one double wide, always; what makes it matter
  is that the double is a true member and that the all-float path is everyone's.
- CORE-MATH: three session closes say "the scalar evaluator changed". The tool says so; the files the check
  executes have not changed since the last clean run.
- IV-88, IV-81, IV-15 tiers: no difference. I add for IV-88 that "three branches" needs an argument or the direct
  `solves` test; for IV-15 that the hull is worth having only past a cap, with a warning.
- Nothing in what I read gives another agent's view on the version number or on a pre-tag installed trial.

Not done / limits of this review: I did not rerun IV-88's repros or IV-81's tried fix (I read the code and the
verifier's facts); Q1's "always one double, always a member" is an argument plus 62 of 62 cases on two seeds, not a
proof checked against the code of `%`; I did not count the pins Q1 and Q3 would change beyond the five named.
