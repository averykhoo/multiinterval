# IV-75 open note: far hull of sin_rev/cos_rev/tan_rev (checked at 32074b4)

Verdict: nothing to fix. No code change.

Oracles (IV-75-hull-oracle.py = gmpy2 2600 bits; IV-75-hull-vs-union.py = hull vs union of the library's own first and
last branches, and those branches vs gmpy2; rename to o.py to import). Both classes; x >= 6400 wide, |x| to ~3e17,
some one side infinite; c float/exact/mixed, open/closed.

Last clean runs (seeds 4-6): 15,322 calls, 0 branch differences, 2 end differences, both explained below; 12 type-only,
all at the value 0. Earlier runs (seeds 1-3, about 8,800 calls, while the oracle was being corrected): 1 end
difference, explained below. tests/test_far_hull_ends.py at FUZZ_MULTIPLIER=10, -n 2: 14 passed, 170 s (MPFR 4000
bits, x out to 2**1023).

End differences (all: the union is looser than the exact solutions, the hull is right):
1. a c piece of floats that reaches sin/cos' image end +-1: the image cut types the end exact, so a branch gives an
   enclosure with no solution past the hull's end (D-157 item 2; reverse._periodic_hull docstring). E.g.
   cos_rev(M(0.9999999999999999, 1.0, start_closed=False), M(-16639123049141, F('-16639123042731.926'),
   start_closed=False, end_closed=False)): hull starts [-16639123049140.498, union (-16639123049140.5.
2. the same, with an exact int end of x between two doubles: cos_rev(M.parse('[-1.0, 0.2958779578995709)'),
   M(-2.8823037615171814e+17, -288230376151711704)) ends at the double below x's end; no t of x rounds above it.

Type of an exact 0 (not changed): cos_rev(M(-0.3, 1), M(-7, 0.0)) ends at 0.0, the same c over M(-7000, 0.0) at int 0
(likewise for a low end). Same value and flag. D-31 (a tie goes to the exact type) allows the int.
