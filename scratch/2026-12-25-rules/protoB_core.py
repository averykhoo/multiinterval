"""prototype of 'an open rounded end is closed when its double is in the exact set' (IV-106 rule), as a wrapper.
PROTO_B = forward | reverse | all. importable as a pytest plugin (-p protoB) or a module. changes no tracked file."""
import inspect, os, sys, pkgutil, importlib, functools, warnings
import multiinterval
from multiinterval import kernel, ops, functions, reverse, applicator
from multiinterval.rounding import is_float

MODE = os.environ.get('PROTO_B', 'all')
STATS = {'calls': 0, 'changed': 0}

def close_ends(r, e):
    """r: nearest result cuts, e: tightest outward enclosure of the exact result. close each open float end of r whose
    double is a point of e"""
    if not r or not e:
        return r
    out, changed = [], False
    for lo, lc, hi, hc in kernel.pieces(r):
        if not lc and is_float(lo) and kernel.contains_point(e, lo):
            lc = changed = True
        if not hc and is_float(hi) and kernel.contains_point(e, hi):
            hc = changed = True
        out.append(kernel.piece(lo, hi, lc, hc))
    if not changed:
        return r
    STATS['changed'] += 1
    return kernel.normalize(out)

def quiet(f, *a, **k):
    with applicator.recorded():
        return f(*a, **k)

def wrap_kw(f):
    sig = inspect.signature(f)
    @functools.wraps(f)
    def g(*args, **kw):
        b = sig.bind(*args, **kw); b.apply_defaults()
        r = f(*b.args, **b.kwargs)
        if b.arguments['outward']:
            return r
        STATS['calls'] += 1
        b.arguments['outward'] = True
        try:
            e = quiet(f, *b.args, **b.kwargs)
        except Exception:
            return r
        return close_ends(r, e)
    g._orig = f
    return g

def wrap_rev(f):
    @functools.wraps(f)
    def g(name, c, x, preimage, solves, given, periodic, outward):
        r = f(name, c, x, preimage, solves, given, periodic, outward)
        if outward:
            return r
        STATS['calls'] += 1
        try:
            e = quiet(f, name, c, x, preimage, solves, given, periodic, True)
        except Exception:
            return r
        return close_ends(r, e)
    g._orig = f
    return g

def install():
    targets = {}
    if MODE in ('forward', 'all'):
        for m, names in ((ops, 'reciprocal add sub mul div fma power'), (functions, 'apply atan2 pow_ hypot')):
            for n in names.split():
                f = getattr(m, n); targets[id(f)] = (f, wrap_kw(f))
    if MODE in ('reverse', 'all'):
        f = reverse._nearest_or_outward; targets[id(f)] = (f, wrap_rev(f))
    mods = [importlib.import_module(m.name) for m in pkgutil.iter_modules(multiinterval.__path__, 'multiinterval.')
            if not m.name.endswith('_gmpy2')]
    for mod in mods:
        for k, v in list(vars(mod).items()):
            if id(v) in targets and targets[id(v)][0] is v:
                setattr(mod, k, targets[id(v)][1])

def uninstall():
    for mod in list(sys.modules.values()):
        if getattr(mod, '__name__', '').startswith('multiinterval'):
            for k, v in list(vars(mod).items()):
                if hasattr(v, '_orig') and callable(v):
                    setattr(mod, k, v._orig)

if os.environ.get('PROTO_B_AUTO', '1') == '1':
    install()
