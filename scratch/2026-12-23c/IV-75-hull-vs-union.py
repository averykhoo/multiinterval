"""the hull against the union of the library's own first and last branches (more of them than a walk takes), and
those branches against the gmpy2 ones"""
import random, sys, time
import o
from o import *

def lib_branch(name, c, k, outward):
    return reverse.branch_preimage(c.cuts, getattr(reverse, '_' + name.upper()).branch(k), outward)

def main(seed, seconds):
    random.seed(seed); start = time.time(); n = 0; bad = []; diff = []; types0 = 0
    mine = o.preimage
    while time.time() - start < seconds:
        name = random.choice(('sin', 'cos', 'tan')); x = o.xpiece()
        if x.sup - x.inf < 6400: continue
        ends = [v for v in (x.inf, x.sup) if abs(v) != INF]
        c = o.cset(name, ends); img = M(-1, 1)
        if not c or (name != 'tan' and (img.issubset(c) or not c & img)): continue
        if name == 'tan' and not (c & M(-INF, INF, start_closed=False, end_closed=False)): continue
        o._INV.clear()
        for cls in (M, O):
            got = o.run(name, c, x, cls)
            o.preimage = lib_branch
            want = o.expected(name, c, x, cls is O)
            o.preimage = mine
            if not want: continue
            n += 1
            if got.cuts != want:
                bad.append(1)
                if len(bad) <= 6: print('HULL', name, cls.__name__, repr(c), repr(x), '\n  got ', repr(got), '\n  want', repr(M.from_cuts(want)), flush=True)
            elif o.types(got.cuts) != o.types(want):
                types0 += 1
            # the branches themselves, a few at each end
            for t in ends:
                k0 = index(name, t)
                for k in range(k0 - 2, k0 + 3):
                    a, b = lib_branch(name, c, k, cls is O), mine(name, c, k, cls is O)
                    if a != b:
                        diff.append(1)
                        if len(diff) <= 4: print('BRANCH', name, cls.__name__, repr(c), k, '\n  lib ', repr(M.from_cuts(a)), '\n  gmp ', repr(M.from_cuts(b)), flush=True)
    print('seed', seed, 'calls', n, 'hull mismatches', len(bad), 'type only', types0, 'branch differences', len(diff))

main(int(sys.argv[1]), float(sys.argv[2]))
