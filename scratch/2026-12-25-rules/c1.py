import warnings, math, time
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, reverse as r
import flint
flint.ctx.prec = 400
pi = flint.arb.pi()
A = 10**20
for lo in (A, A + 1):
    X = M(lo, A + 16383)
    t = time.time(); print(f'sin_rev(0.5, M({"10**20" if lo == A else "10**20+1"}, 10**20+16383)) =', r.sin_rev(0.5, X), round(time.time() - t, 2), 's')
d0, d1 = 1e20, math.nextafter(1e20, math.inf)
print('doubles:', int(d0) - A, int(d1) - A, 'x holds d0:', d0 in M(A, A + 16383), 'd1:', d1 in M(A, A + 16383), '; M(A+1,..) holds d0:', d0 in M(A + 1, A + 16383))
# exact solutions of sin t = 1/2 in [A, A+16383]: t = pi/6 + 2k pi and 5pi/6 + 2k pi
def count(lo, hi):
    n = 0
    for off in (flint.arb(1) / 6, flint.arb(5) / 6):
        klo = ((flint.arb(lo) / pi - off) / 2).ceil(); khi = ((flint.arb(hi) / pi - off) / 2).floor()
        klo, khi = int(klo.unique_fmpz()), int(khi.unique_fmpz())
        n += khi - klo + 1
    return n
mid = A + 8192
print('solutions in [A, A+16383]:', count(A, A + 16383), ' rounding to 1e20 (below A+8192):', count(A, mid), ' rounding to next double 1e20+16384 (above A+8192):', count(mid, A + 16383))
print('solutions in [A+1, A+16383]:', count(A + 1, A + 16383))
# is any double an exact solution? sin(d) == 0.5 never for a nonzero rational d (irrational), so no double is in the exact set.
for lo, hi in ((A, A+16383), (A+1, A+16383), (A, A+16384), (A-1, A+16383)):
    print((lo - A, hi - A), r.sin_rev(0.5, M(lo, hi)), '| open hi:', r.sin_rev(0.5, M(lo, hi, end_closed=False)))
print('float x [1e20, next):', r.sin_rev(0.5, M(d0, d1, end_closed=False)), ' (1e20, next):', r.sin_rev(0.5, M(d0, d1, start_closed=False, end_closed=False)))
print('outward:', __import__('multiinterval').OutwardMultiInterval and r.sin_rev(0.5, __import__('multiinterval').OutwardMultiInterval(A, A + 16383)))
# simpler non-periodic face of the same rule
P = M.parse
for e in ["r.sqr_rev(M(2.0, 2.0000000000000004), P('(1.4142135623730951, 2]'))", "r.sqr_rev(M(2.0, 3.0), P('(1.4142135623730951, 2]'))",
          "r.pown_rev(P('(-2.2e-309, 0)'), -1, P('(-inf, -2)'))", "r.pown_rev(P('(-2.2e-309, -1e-309)'), -1, P('(-inf, -2)'))",
          "r.sin_rev(0.5, P('(0, 1e400)'))" ]:
    print(e, '->', eval(e.replace('1e400', '10**400')))
