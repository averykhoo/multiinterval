# IV-106: closing an open rounded end whose double is in the exact set (rules review, 2026-12-25)

FROZEN 2026-12-26 (session 2026-12-26c): the study and prototype behind D-175, made by a read-only agent in session
2026-12-23c. Its scripts, with `b1.py` to `b4.py` and the test runs, are on the branch `archive/cloud-2026-12-26` under
`scratch/2026-12-25-rules/`. "Rule B" below is IV-106's rule; "D" is IV-107.

## Findings
- who decided what: D-26 (owner, 2026-09-30) is only about REVERSE ops: x meets the exact answer before rounding; a part
  inside x rounding wholly onto one double is that double, even one x excludes. "to nearest, flags stay; an open end stays
  open" is D-47 (M12, 2026-09-25, actor unrecorded, an agent build: "to nearest, flags stay conservative"),
  rounding.py::round_piece docstring "conservative, not a promise", README rounding section.
- smallest example (b1.py, b2.py): MI('(1.0, 2.0)') / 10 -> (0.1, 0.2). exact set (1/10, 1/5); the double 0.1 is
  0.1000000000000000055 > 1/10, so it IS in the exact set and is left out. FORWARD op. mul_rev(10.0, (1.0, 2.0)) same.
  and mul_rev(10.0, (1.0, 2.0), M(0.1)) = [0.1] but x = M(0, 1) gives (0.1, 0.2): bigger x loses 0.1 (D-26's squeeze holds it only for a point x).
- forward frequency (b3.py, Fractions, 4000 calls per op, both operands open float intervals):
  calls dropping a true double at an end: + 1889 (47%), * 2500 (62%), / 2778 (69%); ends: half of the inexact open ends.
  prototype (protoB.py: close an open float end whose double is in the tight outward enclosure) == independent rule 12000/12000, adds no double outside the exact set.
- reverse frequency (b4.py, Fractions oracle, all-float c random flags): mul_rev 401 of 1495 calls lose a true double (444 doubles), sqr_rev 500 of 1492 (875). with the prototype: 0 lost, 0 non-solutions added.

## The periodic hull (IV-107, d1.py)
- reproduced with c = (0.197, 1.0725543356654108): union hull ends 2.307000543705656e16), _periodic_hull ends 2.3070005437056556e16].
- exact: last solution arc is offsets 339.23..341.98 from x.lo; doubles at 340 (a solution, sin 0.82) and 344 (not, sin -0.97). every solution rounds to ...6556.
  the hull is the right to-nearest end; the union's (6556, 6560) is the open enclosure of the exact peak (sin = 1, D-155 item 1), holding no double.
- rule B leaves both as they are (6560 is no solution). not a rounding-rule question; loses no double.

## Tests, and a rule not to take

- tests under protoB (runs/B_all, 57 files incl. README and module doctests, 75 s cap each): 115 failed in 8 files
  (all_float_gaps 9, far_hull_ends 4, functions 5, mixed_operand_ends 17, mixed_function_ends 52, mixed_reverse_ends 24, periodic_early_exit 3, periodic_ends 1);
  48 files pass whole, README and docstring doctests unchanged (0 failures); test_nested_derivatives hit the cap (150 passed before it).
  the failing ones are the MPFR/gap oracles that encode "an open end stays open" and a few that count calls (wrapper artefact).
- a third rule exists (C): close every open end the rounding moved (the image of the exact set under round-to-nearest, what D-26 does for a squeezed part). it adds doubles outside the exact set.

## Not checked

The whole gate or fuzz on the prototype; the periodic reverse ops, `pow`, `atan2` and modulo with an independent oracle;
the cost of a real build (the prototype computes everything twice); macOS and the gmpy2 backend.

## The prototype (`protoB_core.py`)

A wrapper that changes no tracked file: a pytest plugin (`-p protoB`), `PROTO_B` = forward, reverse or all. `protoB.py`
only loads it under a file name inside the package, so warnings keep the caller's line.

```python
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
```
