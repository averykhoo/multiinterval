# IV-75 far hull, verification round 1 (at 32074b4): FAIL, something is left

An all-float c with one open end, reaching sin/cos' +-1: the far hull is open at a double that solutions in x round to,
where the union of all branches (the listed form) is closed there. Real limits, nothing patched:

    d = 4.9286593718955475e+17
    cos_rev(M(-0.49999999999999994, 1.0, start_closed=False), M(d, d + 192))   holds d (listed)
    cos_rev(M(-0.49999999999999994, 1.0, start_closed=False), M(d, d + 6400))  does not hold d (hull)
    cos_rev(M(-0.49999999999999994, 0.9999, start_closed=False), M(d, d + 6400))  holds d: a smaller c, a larger answer

cos(d + 2) = 0.6145 is in c, and d + 2 rounds to d. Why: the first branch met is cut by the exact 1, so its far end is
rounded outward and it is (d, d + 64) and not the point [d]; the next branch is [d], but floats take the first only.
160 random such calls (|x| 2**52 to 2**60, 6400 wide) against the union with _BRANCH_LIMIT raised: 35 differ in the
flag only. tests/test_far_hull_ends.py::_near exempts it (floats count the first branch only), so it cannot see it.
Outward: no lost solution in seeds 3-4 (3,998 calls, both classes) against gmpy2 at 5000 bits. Seeds 1-2 ran at 700 bits,
too few for tiny values, and their few reports were not rerun.
Lint green. test_far_hull_ends passes at x2; test_mixed_reverse_ends and test_reverse did not finish in 115 s.

# round 2 (b20faaa against 32074b4): PASS
- finding's cos_rev example fixed; its sin_rev example is open in the listed form too (w = 8, 40, 192): not the hull's.
- hull (branch limit lowered) against all branches, 2,380 (c, x) per class: no flag difference but an x end that is
  itself a solution; before, 14 "hull open" in 890. real limit, 150 wide x: 55 open ends before, 0 after.
- old/new, 8,000 calls at the real limit: 28 differ, all nearest, closedness; 2 of them also turn a float end into
  the equal int end of x. outward identical.
- sabotage: no closing, or k + 2 only: 4 tests fail. k + 1 only, or without the `cut` or `outward` guard: all pass.
