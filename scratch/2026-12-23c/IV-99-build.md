# IV-99 build notes (parts a, b)

worktree: .claude/worktrees/wf_07180453-2f0-1, base 32074b4

(a) Dual.constant takes a number: `autodiff._set_or_point` shared with Dual.variable; a constant's number goes
through `_point` (kind of the running derivative, else MultiInterval).
Found: a MultiInterval constant as base or exponent of `**` with an outward operand missed the true derivative
(log u, v - 1 computed to nearest), for a bare MultiInterval set constant too, on 32074b4. Fixed by
`autodiff._in_class_of` in `_pow`. So `MultiInterval(0.1) ** Dual(outward)` results widen by an ulp.
Not changed: newton/solve refuse any constant Dual at their bare-set calls (NestedDerivativeError now for a
number; TypeError on 32074b4 for a set); by itself a number constant is a MultiInterval, which a decorated Dual
refuses (TypeError); Dual.variable(number) stays a MultiInterval inside a derivative.

(b) from_pieces 3-tuple: removed from the docstring and the error text; still accepted
(tests/test_multi_interval.py::test_from_pieces_takes_two_to_four_fields). README, hints never showed it.
CHANGELOG.md Unreleased line about from_pieces still names it (left to the changelog step).

tests: test_autodiff + test_multi_interval 440 passed; test_solver 61 passed; lint green; doctests of the two
modules and README ok.
Sabotage: base sources -> 40 of the new/changed tests red; no `_in_class_of` -> 12 red; MultiInterval instead of
`_point` -> 9 red; 3-tuple refused -> 2 red.
