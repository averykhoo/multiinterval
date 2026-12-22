# IV-65: one Jacobian pass instead of n (2026-12-22, session 2026-12-22a)

FROZEN 2026-12-22 (session 2026-12-22a): the measurement that met IV-65's gate (a whole solve >= 1.5x at some n = 2-8),
the first build, which failed verification, and the second.

## What changed

- `autodiff.py::_Tangent` (private): n derivatives of one value, `+ - * /` and unary minus part by part, owned by one
  `_Pass`. A `Dual` of the one pass carries it; the public API and every chain rule are as they were. The value and each
  function's factor are computed once; the derivative arithmetic is still n times.
- `autodiff.py::_rows`: the one pass, or the n plain passes when the one was refused. `gradient`, `jacobian` and
  `solver.py::_jacobian` all go through it. n = 1 is the plain pass.
- A pass is refused, by a flag on its `_Pass` (F may swallow an exception), when F looks at a derivative (`.derivative`,
  repr, str, `==`, hash, pickle, copy) or a tangent meets another pass's (a nested gradient that uses an outer variable).
  The result is then thrown away and the n plain passes run. A refusal that also voids an outer pass goes straight up to it.
- An exception of F's own, on a pass not refused, is raised as it is from the one call; there is no retry.

## The first build failed verification

It fell back to the n passes on any TypeError or AttributeError, and tangents had no owner. An independent verifier found:

- nested gradients zipped the tangents of different passes: `gradient(lambda x, y: y * gradient(lambda a, b: a + b + x,
  [1, 2])[0], [3, 5])` gave `[0] [2]` for `[0] [1]`; other sizes raised IndexError; a `solve` over such an F lost its root;
- an F that looked at a derivative without raising (isinstance, hasattr, getattr with a default, repr, str, an exception
  swallowed) got a different answer, sometimes wrong;
- a transient TypeError of F's was hidden by the second try.

Its tests had compared whole results only for functions that do none of these.

`Dual` does not tell an inner variable's derivative from an outer's, in the n plain passes too: a nested gradient that uses
an outer variable is not the calculus's value. That is unchanged; the one pass gives exactly what the n passes give.

## Timings (second build)

CPU time (`process_time`), best of 2-3 solves, `max_steps=60`; n = 2, 4, 6 the better of two alternated runs, n = 8 one
run. A 4-core container with other agents' work beside it (load average about 4): the ratios are about +-15%. Old =
de52378. Every solve returned the same boxes in both.

| system | n = 2 | n = 4 | n = 6 | n = 8 |
|---|---|---|---|---|
| chain (tridiagonal, polynomial) | 0.093 -> 0.075 s, 1.2x | 0.386 -> 0.301, 1.3x | 0.997 -> 0.713, 1.4x | 2.300 -> 1.918, 1.2x |
| elem (sin, exp, cos; 3 variables a row) | 0.154 -> 0.096, 1.6x | 0.602 -> 0.379, 1.6x | 1.406 -> 0.909, 1.5x | 2.643 -> 1.716, 1.5x |
| dense (a sin of every variable in every row) | 0.145 -> 0.097, 1.5x | 0.884 -> 0.625, 1.4x | 4.100 -> 2.351, 1.7x | 20.972 -> 10.406, 2.0x |

An F with its own chain rule (`Dual(v, f * x.derivative)`) takes the n passes after an aborted first call: no gain. The
first call stops at the look, so an early look costs little (n = 3: 0.133, 0.128 s old; 0.153, 0.130 s new); a look at the
end of F (`str(result)`) costs nearly a whole extra call: 1.6x the old time at n = 2, 1.5x at n = 3, 1.7x at n = 6 (the
verifier). With a late look at every level of nesting the calls add up: 14 to 39 at 3 levels and n = 2, 120 to 340 at 4
levels and n = 3.

## Checks

- `tests/test_gradient.py`: every function of `Dual`, 5 kinds of set, equal by repr to the n passes; 15 ways of looking at
  a derivative; 12 nested shapes up to 3 levels, outer n = 2 and 3, against plain passes at every level; F's errors from
  one call; 3 levels cost no more calls than the plain passes when no level looks at a derivative. `tests/test_solve.py`: the same for
  `solver._jacobian` with its C¹ verdict, and the lost root.
- The new tests on the first build: 21 red.
- Differential against de52378 (the verifier's scripts): 1500 random cases of `jacobian`, `gradient` and
  `solver._jacobian` with the same results and exceptions, 60 random `solve`s identical. One case, where F raises, warned
  about other terms before the same exception; the number of repeated warnings also differs, F being called less often.
- Sabotage (`tools/sabotage.py`): 10 breaks, 10 red. "a foreign tangent in an output is accepted" first survived; its
  test case was changed to one that shows it.

## Second verification

PASS-WITH-NOTES, no wrong answer. One regression, fixed after it (`Dual._carried`, the verifier's fix): Duals kept from two
finished gradients could not be combined (`_OnePassRefused` reached the user); pinned by
`test_duals_kept_from_two_finished_gradients_combine`. Left as they are, errors or cosmetics only: a Dual of a gradient
still running in another thread is refused; `logging` of a Dual inside F prints a "Logging error" for the discarded
call; a global that F overwrites with a Dual on each call now reads as x_1's pass, where the last pass's was left.
