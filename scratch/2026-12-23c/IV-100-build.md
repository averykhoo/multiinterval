# IV-100 build notes (worktree wf_07180453-2f0-3, base 32074b4)

- category: new StepLimitWarning (no existing one fits: HullWarning = exact result unlistable, PrecisionLimitWarning = one rounding given up, 1 ulp). not ignored by default.
- rule: warn only when max_steps >= the default (10000). every deliberate small max_steps in the repo (docstring max_steps=1; tests 1..2000) is below it.
- emitted with applicator.warn (no applicator edit): attributes to the first frame outside the package (solve n=1 too), silent inside another solver's f.
- continuum, abs(x)-x on [-1,1]: default 6631 roots (3302 unique), widest 0.5, 27 wider than tol; tol=1e-2: 257, no warning.
- tests: test_solver.py, test_errors.py, test_applicator.py, test_solve.py, test_nested_derivatives.py, autodiff/gradient/threadsafe, README, doctests green; lint green.
- sabotage: see commit report; 5 mutations each red.
