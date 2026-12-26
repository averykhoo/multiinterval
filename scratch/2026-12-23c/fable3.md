# fable3: opinion on D-166 (nested derivatives) and D-153/161/162/163, 2026-12-24. Read-only on the repo.
Code: `git archive 1f8303f` in /tmp/claude-0/s/345733957110/scratchpad/f3 ; scripts .../scratchpad/f3s/{a,b,c,d}.py ;
v2.1.1 for comparison: .../scratchpad/v211 ; prototype of an `x.value` warning: .../scratchpad/f3p. Python 3.13.18.

## D-166 verdict: ACCEPT WITH ONE CHANGE (a Dual kept from a finished derivative), rest fine or docs

RAN (b.py, new | v2.1.1):
- leaked from a finished run (box.append(x) inside derivative(.., 3)), then derivative(lambda x: x*stale, 2): [3] | [5];
  stale*stale: [0] | [6]; stale**3: [0] | [27]. same type, other number, no warning.
- cache keyed by str(x.value) keeping Duals: derivative(g,3) twice: [27],[0] | [27],[27].
  BUT gradient(lambda x,y: g(x)*g(y), [2,2]) with that cache: ([192],[0]) | ([192],[192]); true (96, 96). So this
  pattern was already wrong in 2.1.1 for more than one variable; only the one-variable case regressed.
- u = Dual.variable(5) outside: x*u at 2: Dual([5] d [1]) | [7]; x+u: Dual([1] d [0]) | [2]; u alone: Dual([0],[0]) | [1];
  gradient/jacobian entries are Duals too. f(Dual.variable(X)).derivative (no derivative running): unchanged, [24].
  Dual.variable(5) made INSIDE the running function: still [7] (counts as the running variable).
  newton(lambda x: x*u - 5, ..) raises NestedDerivativeError.

Point by point:
1. inner result a Dual: RIGHT, no alternative keeps the outer derivative. Wart: type follows what was used
   (x*0*y gives a set, (x-x)*y a Dual, both value 0); a Dual has no .inf, float(), comparisons, so user code that
   inspects the inner result must read .value. Fine for a provisional API. Nothing to change.
2. number takes the class of the run: RIGHT (the alternative, nearest inside an Outward/newton run, is the unsound one).
   RAN a.py: inner at a number is M alone, O under O, Decorated under D, DecoratedInterval(O) in newton. A user who
   multiplies the inner result by a bare MultiInterval literal gets TypeError under decorated/newton: same rule as any
   bare set beside a decorated Dual, already documented.
3. outside-made Dual a constant: two cases that the record treats as one.
   (a) made by hand outside (loose, `Dual.variable(5)`): result becomes a Dual: loud (type change), principled
       (independent variable; 2.1.1's [7] was the perturbation confusion). ACCEPT. CHANGELOG has it.
   (b) kept from a derivative that is OVER: result stays a set and its number changes silently ([27] -> [0]). No good
       reading of such a Dual exists: it reaches a later run only by a leak or a cache. CHANGE: raise
       NestedDerivativeError (or at least warn) where a Dual of a finished, non-loose run meets a running one
       (`_levels`, `_meets`, `_parts`, `_lifted` already test `owner.done and not owner.loose`). lru_cache is not
       affected (item 4's __eq__ keeps stale keys from hitting). Error now -> a meaning later is compatible; a silent
       constant now -> an error later is a break. This also turns "limit 2 that only the record mentions" (value-keyed
       cache) into a loud error. If not built for 2.2.0: the CHANGELOG must give the silent example, not only x*u.
4. running Duals compare unequal: FINE. RAN: x == x True, x == x+0 True, hash consistent, lru_cache misses per run
   (hits=0, misses=2 for two derivatives). Side effect: a memoised function gets no cache hit across derivative runs and
   an unbounded cache grows by a run's entries each call (newton: many runs). One docs sentence; can wait.
5. abs'' at 0 = {} trv: fine (RAN; over [-1,1] it is [0], the "where differentiable" convention). 
6. newton/solve confirm by decorated values: fine; cost one call more.

x.value silently wrong: CAN it warn cheaply? YES, 6 lines in `Dual.value` (owner running and not the current pass ->
warn), zero cost un-nested (internals read `_value`). PROTOTYPED (f3p): the wrong cases warn; but 10 of 1065 tests in
test_nested_derivatives/autodiff/gradient/solver/solve trip it, among them legitimate reads (own chain rules,
tests that compare values). It cannot tell a read for branching or an own chain rule from arithmetic on the set. So:
a warning only, never an error; optional; additive later. NOT needed for 2.2.0. Also: in newton/solve the function is
also called at bare sets, where `x.value` is an AttributeError, so losing zeros this way needs an isinstance branch
(RAN: with it newton returns () for a zero at 2; without, AttributeError). The docs sentence overstates the risk a bit.

lru_cache shared between M and O: RAN c.py: M(0.1) == O(0.1), equal hashes; h=lru_cache(lambda x: x*0.1): h(M(3)) then
h(O(3)) gives [0.30000000000000004], direct O is (0.3, 0.30000000000000004): the wrong class AND not an enclosure. It has
nothing to do with derivatives: it is M == O. newton after f(M(root)) calls gave a narrower "enclosure"
(…65, …66) than honest (…65, …68). Documentation is enough for 2.2.0 (same in 2.1.1; the cure is M != O or hashes
apart, a 3.0 question). But the warning sits only in autodiff's docstring: put one sentence in README beside
OutwardMultiInterval/newton. Can wait a patch release.

two rare limits:
- fork/asyncio started inside a derivative: RAN: ProcessPoolExecutor(fork) made inside derivative(f, Decorated(O(1))):
  the child's later plain derivative is DecoratedInterval(O) for good; forked inside newton: child's derivative(x*x,2)
  is decorated Outward, its own newton still right. Direction is safe (more enclosing, or a TypeError on mixing), never a
  wrong number seen. ThreadPool started inside: no effect (3.13). NOT run: 3.14 free-threaded, where threads inherit the
  context by default, so the thread case may behave like the fork one there. One docs line; can wait.
- value-keyed cache of Duals: see 3(b).

Not must-change-before-release because hard to change after: nothing but 3(b); README says Dual/derivative/newton are
provisional in 2.x.

## D-153, D-161, D-162, D-163: no disagreement (my earlier views in fable.md/fable2.md stand)
RAN d.py, new | v2.1.1: fma(0) [-0.8, 8] | [-4/5, 8]; a*b+c [-4/5, 8] both; hypot end 3.3120990323358392 (open) |
…839 closed; (-1e-20,1.0)+{0.0,1.0} one piece | two; a real gap stays; cos mixed ends as CHANGELOG; sin_rev hulls as
CHANGELOG. 60x60-piece + and *: same time in both.
Risks only: D-161 3x slower on results with a one-double gap (documented); D-163 item 2 can widen a hull by a period
(nearest class, hull already warned). D-153 item 3: fma and a*b+c differ at a {0} factor; in CHANGELOG.

## NOT checked
no fuzzing; no gmpy2 backend; no 3.14 / free-threaded; asyncio task case; the test suite only on the three-to-five
autodiff/solver files, and only on the prototype copy; the builder's 3(b) cost was read from the code, not built.
