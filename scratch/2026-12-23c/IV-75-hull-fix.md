# IV-75 hull fix round (b20faaa, worktree /home/user/multiinterval/.claude/worktrees/wf_07180453-2f0-10)

Must-fix confirmed for cos_rev: far hull open at a double the union of branches holds (c floats reaching +-1).
The finding's sin_rev example is NOT a defect: sin_rev(M(-1.0, 0.928700487582317, end_closed=False), M(d, d+w)),
d = 1.1664449247476918e+16, is open at d for w = 8, 40, 192 (below the limit, union of all branches) too.

Fix: reverse._periodic_hull walk: for a c reaching an image end, an open end that k+1 or k+2 holds is closed.
Tests: tests/test_far_hull_ends.py, two pinned examples (4 fail without the fix), oracle _near asks k+1, k+2 for the flag.
Flag check against union of up to 400 branches: before 28 diffs in 1899 calls (seed 4); after 0 in 5 runs (~9,700).
Old vs new on 2 x ~3,920 random calls: 19 differ, all MultiInterval, same end values and types.
Time: 0.93 -> 1.26 ms for an open end of c reaching 1 at 4.9e17 (the two extra branches); else unchanged.
