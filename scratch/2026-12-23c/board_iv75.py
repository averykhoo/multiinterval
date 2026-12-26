import sys, time, warnings, math
from fractions import Fraction as F
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.reverse import sin_rev, cos_rev, tan_rev, sqr_rev, pown_rev, abs_rev, cosh_rev, mul_rev
which = sys.argv[1]
if which == '1':
    a = sin_rev(0.5, M(10**20+1, 10**20+16383)); b = sin_rev(0.5, M(10**20, 10**20+16383))
    print('1a', a); print('1b', b, 'b>=a:', (a & b) == a)
    print('10**400:', sin_rev(0.5, M(10**400, 10**400 + 7)), '|', sin_rev(0.5, M(10**400 + 1, 10**400 + 7)))
    c = M.parse('(1, 1.0000000000000002]')
    print('pown', pown_rev(c, 2, M(1 + F(1, 10**40), math.inf)), '|', pown_rev(c, 2, M(1, math.inf)))
if which == '2':
    import math
    r = math.sqrt(2.0)  # the double nearest sqrt 2
    fr = F(r)
    # exact ends tightly around sqrt 2, neither a double
    for eps in (F(1, 10**20), F(1, 10**30), F(1, 2**60)):
        # true sqrt2 : isqrt
        s = F(math.isqrt(2 * 10**80), 10**40)
        x = M(s - eps, s + eps)
        print('2 eps', float(eps), 'sqr_rev(2.0, x)=', sqr_rev(2.0, x) != M(), 'M(2.0)', sqr_rev(M(2.0), x) != M(),
              'pown', pown_rev(2.0, 2, x) != M(), 'abs_rev(r)', abs_rev(r, M(fr - eps, fr + eps)) != M(),
              'cosh', cosh_rev(math.cosh(1.0), M(F(1) - eps, F(1) + eps)) != M(),
              'mul', mul_rev(3.0, 1.0, M(F(1, 3) - eps, F(1, 3) + eps)) != M(), 'outward sqr', sqr_rev(O(2.0), O(s - eps, s + eps)) != O())
    s = F(math.isqrt(2 * 10**80), 10**40)
    print(sqr_rev(2.0, M(s - F(1, 10**30), s + F(1, 10**30))))
    # x with one exact end beside the solution and a far float end
    print('half', sqr_rev(2.0, M(s - F(1, 10**30), 5.0)), sqr_rev(2.0, M(1.0, s + F(1, 10**30))), sqr_rev(2.0, M(s + F(1, 10**30), 5.0)), sqr_rev(2.0, M(1.0, s - F(1, 10**30))))
if which == '3':
    y = M.parse('{[-inf], (-1e300, inf]}'); x = M(0, 2**1030).interior() if hasattr(M, 'interior') else None
    print(type(x), x)
if which == '4':
    for e in (50, 300, 1000, 3000):
        for c in (0.5, M(0.5), F(1, 2)):
            t = time.perf_counter(); r = sin_rev(c, M(0, 10**e)); dt = time.perf_counter() - t
            print('4 sin_rev(%r, M(0, 10**%d)) %.3f s' % (c, e, dt), str(r)[:60])
if which == '94':
    for hi in (1e3, 1e10, 1e50, 1e300):
        for name, c in (('float', M(0.5)), ('mixed', M(F(1, 4), 0.5)), ('interval', M(0.25, 0.5))):
            for f in (sin_rev, cos_rev, tan_rev):
                x = M.parse('(%r, %r)' % (-hi, hi))
                t = time.perf_counter(); r = f(c, x); dt = time.perf_counter() - t
                print('94 %s c=%s x=+-%g %.1f ms' % (f.__name__, name, hi, dt * 1e3), str(r)[:70])
