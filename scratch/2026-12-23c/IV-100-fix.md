# IV-100 fix round (worktree wf_07180453-2f0-11, base d80a61a)

- must-fix confirmed: abs(x)-x, x*0, x-x: (n+1) unique single points alternate with n unproved pieces (tol .1/.01/.001); default 6677/3326.
- holds only where f is exactly 0 at points: sin^2+cos^2-1 gives 1 unique of 129. docstring says so.
- also narrowed "such a call runs out of max_steps first" to a continuum much wider than tol.
- test_a_continuum_alternates_unique_points_and_unproved_pieces; prose fix, so it passes on d80a61a's code too.
- Sabotage: solver.py::_finish returns the piece without splitting off zero ends -> both cases red; restored, green.
- tests/test_solver.py 72 passed; solver doctests 3 passed; tools/lint.sh exit 0; context-engine lint not run (see report).
