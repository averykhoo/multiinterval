import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import protoF, functools
exec(open(os.path.join(os.path.dirname(__file__), 'f1.py')).read().split("for e in [")[0])
for e in ["M(1) == 1", "1 == M(1)", "M(1) != 1", "M(1) == 1.0", "hash(M(1)) == hash(1) == hash(1.0) == hash(F(1)) == hash(O(1))",
          "M(1) == O(1)", "F(1) == M(1)", "M(1) == True", "True == M(1)", "M(1) == Decimal(1)", "M(1) in [1]", "M(1) in {1}", "1 in {M(1)}", "{M(1): 'a'}.get(1)", "{1: 'a', M(1): 'b', 1.0: 'c', O(1): 'd'}",
          "M(1) == float('nan')", "M(math.inf) == math.inf", "M(1) == np.float64(1)", "np.float64(1) == M(1)", "np.int64(1) == M(1)",
          "M(1) == np.array([1, 2])", "np.array([1, 2]) == M(1)", "np.array([M(1), M(2)], dtype=object) == 1", "np.equal(M(1), 1)",
          "D(M(1)) == M(1)", "D(M(1)) == 1", "mi.Dual(M(1)) == 1 if True else 0", "mi.Dual(M(1)) == M(1)", "M() == 0", "(M(0) == 0, bool(M(0)), bool(0))", "M(0) == False", "[0, 1, 2].index(M(1))",
          "M(0.1) + 0.2 == 0.30000000000000004", "O(0.1) + 0.2 == 0.30000000000000004", "M(1, 2) == 1",
          "(M(0.5) == 0.5, O(0.5) == 0.5, M(0.5) == O(0.5), M(F(1,2)) == 0.5, M(0.5) == M(F(1,2)))",
          "M(2**53 + 1) == float(2**53)", "mi.ieee1788.Interval if hasattr(mi, 'ieee1788') else None",
          "(mi.TimeDeltaInterval(datetime.timedelta(1)) == datetime.timedelta(1))"]:
    show(e)
@functools.lru_cache
def f(x): return x + 1
print('lru_cache: f(1) then f(M(1)) ->', f(1), repr(f(M(1))), '| typed cache info', f.cache_info())
protoF.uninstall()
f.cache_clear(); print('today:    f(1) then f(M(1)) ->', f(1), repr(f(M(1))))
import timeit
a, b = M(1, 2), M(1, 2); s = {M(i) for i in range(1000)}
for lab, inst in (('today', protoF.uninstall), ('proto', protoF.install)):
    inst(); print(lab, 'eq set-set %.0f ns' % (timeit.timeit(lambda: a == b, number=200000) / 200000 * 1e9), 'hash point %.0f ns' % (timeit.timeit(lambda: hash(M(1)), number=1) * 0 + timeit.timeit('hash(p)', globals={'p': M(1)}, number=200000) / 200000 * 1e9))
