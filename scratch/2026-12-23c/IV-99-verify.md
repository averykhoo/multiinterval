# IV-99 verify, round 1 (commit 1a124cb against 32074b4)
FAIL, one defect: `autodiff._in_class_of` rebuilds a base/exponent that is already outward as a plain
OutwardMultiInterval, so with `class S(OutwardMultiInterval)`, derivative(lambda x: 0.5 ** x, S(.3, .7)) is an
OutwardMultiInterval (S on 32074b4); the value stays S. Same for S(.5) ** x, x ** S(.5).
Otherwise good: constant == bare number in derivative/nested/gradient, 3200 cases; errors as variable's;
truth check against arb: no miss for constants beside an outward variable (old misses c ** x); from_pieces unchanged.
Tests: autodiff+multi_interval 440, solver+solve+doctests 184, nested 294, gradient+warnings 496; lint green.
Sabotage: no _in_class_of 12 red, no _point 9 red, bool guard 1 red, 3-tuple refused 2 red. All restored.
Note: older miss, unchanged: MultiInterval variable with an outward constant (c / x) gives an outward result that misses.

# round 2 (bbbedf5 against 32074b4): started
r2: 363+148+5 green, lint green; subclass repro fixed; 4320-case old/new diff: only M/N constant beside outward changed, class now the value's
r2 verdict PASS. truth check 8100 cases no miss (old: 30+ on c**x, x**c). 6 sabotages all red, restored. nested 294, gradient+solve 491 green. Note: 'raises a TypeError' in newton/solve doc holds only where the derivative is needed; a rootless box gives (), as the bare number does.
