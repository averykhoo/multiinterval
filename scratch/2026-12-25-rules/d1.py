import warnings, math, sys, os
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, reverse as r, kernel, elementary
from multiinterval.fmt import format_cuts
import flint; flint.ctx.prec = 300
fn = r._SIN
xlo, xhi = 2.3070005437056216e+16, 2.307000543705656e+16
part = M(xlo, xhi).cuts
def both(c):
    first = elementary.floor_over_pi(xlo, fn.offset)[0] - 1; last = elementary.floor_over_pi(xhi, fn.offset)[0] + 1
    brs = {k: kernel.intersection(r.branch_preimage(c, fn.branch(k), False), part) for k in range(first, last + 1)}
    union = kernel.union(*brs.values())
    hull = r._to_own_ends(fn, c, part, r._periodic_hull(fn, c, part, first, last, False))
    return union, hull, brs, last
for lowc in (F(197, 1000), 0.197):
    c = M(lowc, 1.0725543356654108, start_closed=False, end_closed=False).cuts
    union, hull, brs, last = both(c)
    print(type(lowc).__name__, 'union hull:', format_cuts(kernel.hull(union)), '| hull:', format_cuts(hull))
    for k in range(last - 4, last + 1): print('   branch', k, format_cuts(brs[k]))
    print('   last pieces of union:', format_cuts(union[-6:]))
# exact: is x's closed end a solution, and which reals near the end solve sin t in (0.197, 1]
def s(t): return flint.arb(F(t).numerator if isinstance(t, float) else t).sin() if True else None
for t in (2.3070005437056556e16, 2.3070005437056558e16, 2.307000543705656e16):
    v = flint.fmpq(int(t)); print(int(t) % 10000, 'sin =', flint.arb(v).sin().str(12))
# the last solution interval before x's end: sin t > 0.197 on (2k pi + asin .197, (2k+1) pi - asin .197)
pi = flint.arb.pi(); a = flint.arb('0.197').asin()
k = int(((flint.arb(int(xhi)) / (2 * pi)).floor()).unique_fmpz())
for kk in (k - 1, k):
    lo, hi = 2 * kk * pi + a, (2 * kk + 1) * pi - a
    print('solution arc', (lo - int(xlo)).str(8), 'to', (hi - int(xlo)).str(8), ' (offsets from x.lo; x.hi offset', int(xhi) - int(xlo), ')')
