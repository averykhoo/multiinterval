"""
the sorted early exit of sin, cos, tan and cot on a many-piece set (IV-47, owner 2026-12-08, 2026-12-10)

`functions._periodic_early_exit` answers at once for a piece wider than 2 pi (710/113), else maps the pieces
cheapest first and stops once the output so far is the whole range ([-1, 1], or the line). the result must be the
reference's, piece for piece (`periodic.EARLY_EXIT = False` maps every piece in order), down to the types of the
ends; only a skipped piece's warning may be missing

* a hypothesis property: early exit == reference, over drawn multi-intervals with wide pieces, exact Fractions,
  floats and huge ends, every function, to nearest and outward
* examples where a huge-end piece is skipped, proved by counting the calls of `elementary.floor_over_pi`
* every warning but a `PrecisionLimitWarning` is exactly the reference's (the pole 0 of cot included); a
  `PrecisionLimitWarning` the early exit does not raise is one of a skipped piece, or one whose end the other pieces
  cover (a dropped warning's end has both neighbouring doubles in the result; a kept one is also the reference's)
* the verifier's counterexamples (IV-47 verify, 2026-12-10): a float 1.0 top must not stop the loop, the pole 0 of cot
  in a skipped piece, a width grid around 2 pi, and the closed-end condition of `_covers`
"""
import math
import re
import warnings
from fractions import Fraction

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from multiinterval import MultiInterval as M
from multiinterval import OutwardMultiInterval as OM
from multiinterval import elementary
from multiinterval import functions
from multiinterval import kernel
from multiinterval import modulo
from multiinterval import periodic
from multiinterval.applicator import warn as lib_warn
from multiinterval.errors import PrecisionLimitWarning

SMALL_INT = st.integers(-20, 20)
FRACTION = st.builds(Fraction, st.integers(-2000, 2000), st.integers(1, 300))
FLOAT = st.floats(-20, 20, allow_nan=False, allow_infinity=False)
HUGE = st.builds(lambda k, d: 10 ** k + d, st.integers(50, 400), st.integers(-3, 3))
HUGE_FLOAT = st.sampled_from([1e200, -1e200, 1e300, 1.7e308, 2.0 ** 90])
END = st.one_of(SMALL_INT, FRACTION, FLOAT, HUGE, HUGE_FLOAT, st.just(0), st.just(Fraction(1, 3)))
WIDTH = st.one_of(st.integers(0, 3), st.floats(0, 12), st.builds(Fraction, st.integers(0, 4000), st.integers(1, 300)),
                  st.sampled_from([7, 6, Fraction(13, 2), 2 ** 70]))
PIECE = st.tuples(END, WIDTH, st.booleans(), st.booleans())
FUNCS = st.sampled_from(['sin', 'cos', 'tan', 'cot'])


def build(pieces, cls=M):
    x = cls()
    for a, w, ca, cb in pieces:
        if isinstance(w, float) and not isinstance(a, float):
            w = Fraction(w)  # an int or Fraction end plus a float width stays exact
        b = a + w
        if b < a:  # a float end plus a float width can round
            b = a
        if a == b:
            ca = cb = True
        x = x | cls(a, b, start_closed=ca, end_closed=cb)
    return x


def run(x, name, early):
    old = periodic.EARLY_EXIT
    periodic.EARLY_EXIT = early
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            out = getattr(x, name)()
    finally:
        periodic.EARLY_EXIT = old
    return out, sorted((w.category.__name__, str(w.message)) for w in caught)


def split(found):
    """(the warnings but PrecisionLimitWarning, the PrecisionLimitWarnings)"""
    return [w for w in found if w[0] != 'PrecisionLimitWarning'], [w for w in found if w[0] == 'PrecisionLimitWarning']


@settings(max_examples=300, deadline=None)
@given(st.lists(PIECE, min_size=1, max_size=7), FUNCS, st.booleans())
def test_early_exit_equals_reference(pieces, name, outward):
    x = build(pieces, OM if outward else M)
    new, new_warnings = run(x, name, True)
    ref, ref_warnings = run(x, name, False)
    assert repr(new._cuts) == repr(ref._cuts)  # the types of the ends too (1 against 1.0)
    assert split(new_warnings)[0] == split(ref_warnings)[0]  # every other warning is exactly the reference's
    for w in split(new_warnings)[1]:
        assert w in ref_warnings


def count_floor_calls(monkeypatch):
    calls = []
    real = elementary.floor_over_pi

    def counting(x, *a, **k):
        calls.append(x)
        return real(x, *a, **k)

    monkeypatch.setattr(elementary, 'floor_over_pi', counting)
    return calls


HUGE_PIECES = M(10 ** 5000, 10 ** 5000 + 1) | M(3 * 10 ** 4000, 3 * 10 ** 4000 + 1) | M(Fraction(10 ** 3000 + 1, 7), Fraction(10 ** 3000 + 2, 7))


def test_a_huge_piece_is_skipped_when_a_cheap_one_holds_the_range(monkeypatch):
    x = M(1, 5) | HUGE_PIECES  # sin over [1, 5] holds a maximum and a minimum
    calls = count_floor_calls(monkeypatch)
    out, _ = run(x, 'sin', True)
    early = len(calls)
    calls.clear()
    ref, _ = run(x, 'sin', False)
    assert out == ref == M(-1, 1)
    assert early == 2  # the two ends of [1, 5]
    assert len(calls) == 8 and any(c == 10 ** 5000 for c in calls)  # the reference reduces every end


@pytest.mark.parametrize('name', ['sin', 'cos', 'tan', 'cot'])
def test_a_wide_piece_reduces_nothing(monkeypatch, name):
    x = M(0, 7) | HUGE_PIECES
    calls = count_floor_calls(monkeypatch)
    out, _ = run(x, name, True)
    assert calls == []
    assert out == run(x, name, False)[0]


@pytest.mark.parametrize('name, cheap', [('tan', M(1, 5)), ('cot', M(Fraction(-1, 2), Fraction(32, 5)))])
def test_the_line_from_a_cheap_piece_with_two_poles_skips_the_rest(monkeypatch, name, cheap):
    # tan over [1, 5] holds the poles at pi/2 and 3 pi/2; cot over [-1/2, 6.4] those at 0, pi, 2 pi: the line
    x = cheap | HUGE_PIECES
    calls = count_floor_calls(monkeypatch)
    out, _ = run(x, name, True)
    early = list(calls)
    calls.clear()
    ref, _ = run(x, name, False)
    assert out == ref == M(float('-inf'), float('inf'))
    assert not any(abs(c) > 10 ** 1000 for c in early)  # no huge end was reduced
    assert any(abs(c) > 10 ** 1000 for c in calls)  # the reference reduced them


def test_the_costly_pieces_are_not_all_skipped_when_the_range_is_not_full(monkeypatch):
    x = M(1, 2) | HUGE_PIECES  # sin over [1, 2] is [0.84, 1]: no exit
    calls = count_floor_calls(monkeypatch)
    out, _ = run(x, 'sin', True)
    assert len(calls) == 8
    assert out == run(x, 'sin', False)[0]


def test_the_range_made_of_two_pieces_stops_the_loop(monkeypatch):
    # [1/2, 2] gives [0.479, 1] and [5/2, 4.8] gives [-1, 0.598] (the minimum 3 pi/2 inside): neither is full, together they are
    x = M(Fraction(1, 2), 2) | M(Fraction(5, 2), Fraction(24, 5)) | HUGE_PIECES
    calls = count_floor_calls(monkeypatch)
    out, _ = run(x, 'sin', True)
    early = len(calls)
    calls.clear()
    ref, _ = run(x, 'sin', False)
    assert out == ref == M(-1, 1)
    assert early == 4 and len(calls) == 10


def test_a_skipped_piece_skips_its_warning():
    # the reference's PrecisionLimitWarning: cos over [-1/3, 1/3 + 2^-k]-like pieces whose two ends tie. here only the
    # claim that matters is proved: whatever the reference warns, early exit warns a subset, and the set is equal
    x = M(1, 5) | M(Fraction(-1, 3), Fraction(1, 3) + Fraction(1, 2 ** 64000)) | M(10 ** 400, 10 ** 400 + 1)
    new, new_warnings = run(x, 'sin', True)
    ref, ref_warnings = run(x, 'sin', False)
    assert new == ref == M(-1, 1)
    assert set(new_warnings) <= set(ref_warnings)


# THE VERIFIER'S COUNTEREXAMPLES (IV-47 verify, 2026-12-10)

def same(x, name):
    """early exit == reference, ends' types and every warning but the PrecisionLimitWarnings; returns the reference"""
    new, new_warnings = run(x, name, True)
    ref, ref_warnings = run(x, name, False)
    assert repr(new._cuts) == repr(ref._cuts)
    assert split(new_warnings)[0] == split(ref_warnings)[0]
    return ref, ref_warnings


def test_a_rounded_float_top_does_not_stop_the_loop():
    # A = [pi/2 + an ulp, 4.6] gives a float 1.0 top, B = [10.5, 11.5] the exact -1; C = [7 + 2^-200, 8] holds an exact
    # maximum: skipping C would give the top Cut(1.0) where the reference has Cut(1) (normalize keeps the exact one)
    x = M(1.5707963267948968, 4.6) | M(10.5, 11.5) | M(7 + Fraction(1, 2 ** 200), 8)
    ref, _ = same(x, 'sin')
    assert repr(ref._cuts[-1]).startswith('Cut(1,')


@pytest.mark.parametrize('name', ['sin', 'cos'])
@pytest.mark.parametrize('outward', [False, True])
def test_a_rounded_float_end_never_counts_as_the_range_end(name, outward):
    cls = OM if outward else M
    same(cls(0.0, Fraction(31, 5)) | cls(-10.995574287564278, -1e-9) | cls(30 + Fraction(1, 2 ** 200), 31), name)
    same(cls(0.0, 3.2) | cls(-10.995574287564278, 0.0, end_closed=False) | cls(Fraction(10 ** 40, 3), Fraction(10 ** 40, 3) + 1), name)
    same(cls(-4.7123889803846897, -1.5707963267948966) | cls(1.5707963267948968, 4.6) | cls(10 ** 30, 10 ** 30 + 1), name)
    same(cls(0.0, 0.0) | cls(-4, -1) | cls(10 ** 30, 10 ** 30 + 1), name)


def test_the_pole_of_cot_in_a_skipped_piece_still_warns():
    for x in (M(0) | M(1, 100), M(0.0) | M(1, 5), M(0) | M(1, 6.4) | M(10 ** 300, 10 ** 300 + 1)):
        _, ref_warnings = same(x, 'cot')
        assert {w[0] for w in ref_warnings} == {'IndeterminateResultWarning'}
        assert run(x, 'cot', True)[1] == ref_warnings


def test_the_wide_bound_is_above_two_pi():
    # 355/113 = 3.14159292035... is above 3.14159266, which is above pi = 3.14159265358... (math.pi is within 1e-15)
    assert Fraction(355, 113) > Fraction(314159266, 10 ** 8) > Fraction(math.pi) + Fraction(1, 10 ** 9)
    assert functions._WIDE == 2 * Fraction(355, 113)

    def is_wide(lo, hi):
        return periodic.is_wide(lo, hi, functions._WIDE)
    assert not is_wide(0, Fraction(710, 113))  # strictly above
    assert is_wide(0, Fraction(710, 113) + Fraction(1, 10 ** 30))
    assert is_wide(0, math.nextafter(float(Fraction(710, 113)), 10.0))


@pytest.mark.parametrize('name', ['sin', 'cos', 'tan', 'cot'])
@pytest.mark.parametrize('outward', [False, True])
def test_the_width_grid_around_two_pi(name, outward):
    cls = OM if outward else M
    widths = [6, 6.1, 6.2, 6.28, 6.2831, 6.283185307179586, Fraction(710, 113), 6.2832, 6.29, 6.3, 7, 8]
    lows = [0, 1, Fraction(1, 3), 1.75, 0.5, -3, -3.141592653589793, 1.5707963267948966, -1.5707963267948966]
    for low in lows:
        for w in widths:
            if isinstance(low, Fraction) and isinstance(w, float):
                w = Fraction(w)
            for lo_closed in (True, False):
                for hi_closed in (True, False):
                    x = cls(low, low + w, start_closed=lo_closed, end_closed=hi_closed) | cls(100, Fraction(201, 2))
                    same(x, name)
    for lo, hi in ((-math.inf, 0), (0, math.inf), (-math.inf, math.inf)):
        same(cls(lo, hi) | cls(100, Fraction(201, 2)), name)


def test_a_width_below_the_bound_is_not_wide():
    # [7/4, 31/4] is 6 wide: one minimum inside, no maximum (7.854 is past it); a bound of 6 would call it full
    x = M(Fraction(7, 4), Fraction(31, 4)) | M(100, Fraction(201, 2))
    ref, _ = same(x, 'sin')
    assert ref != M(-1, 1)
    y = M(Fraction(1, 10), Fraction(31, 5)) | M(100, Fraction(201, 2))  # 6.1 wide: the minimum at pi inside, the maximum 2 pi = 6.283 not
    ref, _ = same(y, 'cos')
    assert ref != M(-1, 1)


def test_open_ends_meeting_at_a_point_neither_holds_do_not_cover():
    # sin over [-2, 0) is [-1, 0) (the ends' values), over (0, 2] is (0, 1]: no exit, the point 0 is in neither; the
    # costly piece holds it ([3, 3.5] crosses pi) and completes the range, so stopping at the first two would be wrong
    x = M(-2, 0, end_closed=False) | M(0, 2, start_closed=False) | M(3 + Fraction(1, 2 ** 200), Fraction(7, 2))
    ref, _ = same(x, 'sin')
    assert ref == M(-1, 1)
    y = M(-2, 0, end_closed=False) | M(0, 2, start_closed=False) | M(7 + Fraction(1, 2 ** 200), Fraction(15, 2))
    ref, _ = same(y, 'sin')
    assert 0 not in ref and ref != M(-1, 1)


# PRECISION LIMIT WARNINGS THE OTHER PIECES COVER (owner, 2026-12-10)

def fake_warning(monkeypatch):
    """a lower_end that also warns, naming the end it returns, so any one-extremum piece warns"""
    real = functions._Function.lower_end

    def warns(self, ends, want=-1):
        end = real(self, ends, want)
        lib_warn(PrecisionLimitWarning, f'fake end {end[0]!r}')
        return end

    monkeypatch.setattr(functions._Function, 'lower_end', warns)


def end_of(message):
    return float(re.match(r'fake end (\S+)$', message).group(1))


def test_a_dropped_warning_is_covered_and_a_kept_one_is_the_references(monkeypatch):
    fake_warning(monkeypatch)
    real = periodic.end_is_covered
    dropped = []

    def spy(per_piece, index, warned=frozenset()):
        answer = real(per_piece, index, warned)
        if answer:
            dropped.append([e for q in per_piece[index] for e in (q[0], q[2]) if isinstance(e, float) and abs(e) != math.inf])
        return answer

    monkeypatch.setattr(periodic, 'end_is_covered', spy)
    seen = {'dropped': 0, 'kept': 0}

    # with the always-warning lower_end a drop needs a warned piece covered by a piece that does not warn (a monotone
    # one), which random pieces rarely give: these two examples pin both branches (one dropped, one kept) every run
    @example([(Fraction(1, 2), Fraction(3, 2), True, True), (Fraction(13, 2), 1, True, True)], 'sin')
    @example([(Fraction(1, 2), Fraction(3, 2), True, True), (5, 1, True, True)], 'sin')
    @settings(max_examples=200, deadline=None)
    @given(st.lists(PIECE, min_size=2, max_size=6), st.sampled_from(['sin', 'cos']))
    def prop(pieces, name):
        x = build(pieces)
        dropped.clear()
        new, new_warnings = run(x, name, True)
        ref, ref_warnings = run(x, name, False)
        assert repr(new._cuts) == repr(ref._cuts)
        kept = split(new_warnings)[1]
        for w in kept:
            assert w in ref_warnings
        seen['kept'] += len(kept)
        for ends in dropped:  # every dropped warning's ends have both neighbouring doubles inside the result
            seen['dropped'] += 1
            for e in ends:
                piece = M(math.nextafter(e, -math.inf), math.nextafter(e, math.inf))
                assert kernel.is_subset(piece._cuts, new._cuts), (e, new)

    prop()
    assert seen['kept'] > 0 and seen['dropped'] > 0


def test_the_covered_warning_is_dropped_where_no_early_exit_happens(monkeypatch):
    # sin over [1/2, 2] is [0.479, 1] (one maximum: it warns, naming 0.479); over [6.5, 7.5] it is [0.215, 0.938] and
    # holds 0.479 with its neighbours; no minimum anywhere, so no early exit, and the warning is still dropped
    fake_warning(monkeypatch)
    x = M(Fraction(1, 2), 2) | M(Fraction(13, 2), Fraction(15, 2))
    new, new_warnings = run(x, 'sin', True)
    ref, ref_warnings = run(x, 'sin', False)
    assert repr(new._cuts) == repr(ref._cuts) and new != M(-1, 1)
    assert len(ref_warnings) == 1 and new_warnings == []
    e = end_of(ref_warnings[0][1])
    assert kernel.is_subset(M(math.nextafter(e, -math.inf), math.nextafter(e, math.inf))._cuts, new._cuts)


def test_an_uncovered_warning_is_kept(monkeypatch):
    fake_warning(monkeypatch)
    x = M(Fraction(1, 2), 2) | M(5, 6)  # [0.479, 1] and [-0.959, -0.279]: nothing covers 0.479
    new, new_warnings = run(x, 'sin', True)
    ref, ref_warnings = run(x, 'sin', False)
    assert new_warnings == ref_warnings and len(new_warnings) == 1


def test_a_real_compare_warning_is_dropped_when_covered_and_kept_when_not():
    x = 1 + Fraction(1, 2 ** 16000)  # cot there is a hair below cot 1.0 (sin and cos compare no such ends, IV-81)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(elementary.backend, 'fast', None)
        mp.setattr(elementary, '_WORK_BUDGET', 1 << 30)
        piece = M(1.0, x)
        covered = piece | M(4, 5)  # [-0.296, 0.864] holds cot 1.0 = 0.642 and its neighbours
        alone = piece | M(Fraction(1, 10), Fraction(1, 5))
        for y, count in ((covered, 0), (alone, 1)):
            new, new_warnings = run(y, 'cot', True)
            ref, ref_warnings = run(y, 'cot', False)
            assert repr(new._cuts) == repr(ref._cuts)
            assert len(split(ref_warnings)[1]) == 1 and len(split(new_warnings)[1]) == count


def test_the_cover_needs_both_neighbouring_doubles():
    e = 0.4794255386042030
    below, above = math.nextafter(e, -math.inf), math.nextafter(e, math.inf)
    mine = [(e, True, 1, True)]
    assert periodic.end_is_covered([mine, [(e, True, 0.9, True)]], 0) is False  # nothing below e
    assert periodic.end_is_covered([mine, [(0.1, True, e, True)]], 0) is False  # nothing above e
    assert periodic.end_is_covered([mine, [(below, True, above, True)]], 0) is True
    assert periodic.end_is_covered([mine, [(0.1, True, 0.9, True)]], 0) is True
    assert periodic.end_is_covered([mine, [(0.1, True, 0.9, False)]], 0) is True  # open far end: still holds both
    assert periodic.end_is_covered([mine, [(below, False, above, True)]], 0) is False  # below is not held
    assert periodic.end_is_covered([[(Fraction(1, 3), True, 1, True)], [(0.1, True, 0.9, True)]], 0) is False  # not a double


# X % M AND DIVMOD(X, M) FOR A SCALAR M (owner, 2026-12-10: "divmod so do that too")
#
# the remainder takes the sorted early exit (`modulo._mod_by_scalar`); the quotient never does: a skipped piece's integers
# are not in the others' (each piece holds its own quotients), so `divmod_` keeps `floordiv` whole and only the remainder
# half is shortened. float operands (a rounded result keeps each piece's flag, so a skipped piece's rounded end could
# differ) take the reference path

MODULI = st.sampled_from([1, 2, 3, 7, -1, -2, -7, Fraction(1, 3), Fraction(-5, 7), Fraction(10 ** 30, 7), 10 ** 30, -10 ** 30,
                          0.5, -2.5, 3.0, 1e200, math.inf, -math.inf])
MSTART = st.one_of(st.integers(-30, 30), st.builds(Fraction, st.integers(-3000, 3000), st.integers(1, 97)),
                   st.floats(-30, 30, allow_nan=False, allow_infinity=False),
                   st.builds(lambda k, d: 10 ** k + d, st.integers(20, 400), st.integers(-3, 3)),
                   st.builds(lambda k, d: -10 ** k + d, st.integers(20, 400), st.integers(-3, 3)))
MPIECE = st.tuples(MSTART, st.integers(0, 24), st.sampled_from([0, Fraction(1, 10 ** 30), Fraction(-1, 10 ** 30)]),
                   st.booleans(), st.booleans())


def mod_set(pieces, m):
    x = M()
    for a, k, extra, ca, cb in pieces:
        w = abs(Fraction(m)) * Fraction(k, 8) + extra if abs(m) != math.inf else Fraction(k)
        if w < 0:
            w = Fraction(0)
        b = a + w if not isinstance(a, float) else a + float(w)
        if b < a:
            b = a
        if a == b:
            ca = cb = True
        x = x | M(a, b, start_closed=ca, end_closed=cb)
    return x


def run_mod(x, m, early, divmod_=False):
    old = periodic.EARLY_EXIT
    periodic.EARLY_EXIT = early
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            out = divmod(x, m) if divmod_ else x % m
    finally:
        periodic.EARLY_EXIT = old
    if divmod_:
        out = tuple(repr(o._cuts) for o in out)
    else:
        out = repr(out._cuts)
    return out, sorted((w.category.__name__, str(w.message)) for w in caught)


@settings(max_examples=300, deadline=None)
@given(st.lists(MPIECE, min_size=1, max_size=7), MODULI, st.booleans())
def test_mod_early_exit_equals_reference(pieces, m, as_set):
    x = mod_set(pieces, m)
    divisor = M(m) if as_set else m
    for dm in (False, True):
        assert run_mod(x, divisor, True, dm) == run_mod(x, divisor, False, dm)  # the set, end types and every warning


def count_boxes(monkeypatch):
    calls = []
    real = modulo._box

    def counting(x, y):
        calls.append(x)
        return real(x, y)

    monkeypatch.setattr(modulo, '_box', counting)
    return calls


MOD_HUGE = M(10 ** 5000 + 1, 10 ** 5000 + 2) | M(10 ** 100000 + 1, 10 ** 100000 + 2) | M(-10 ** 3000, -10 ** 3000 + 1)


def test_mod_a_wide_piece_maps_nothing(monkeypatch):
    x = M(0, Fraction(21, 2)) | MOD_HUGE  # wider than 10
    calls = count_boxes(monkeypatch)
    out, _ = run_mod(x, 10, True)
    assert calls == []
    assert out == run_mod(x, 10, False)[0]
    assert (x % 10) == M(0, 10, end_closed=False)


def test_mod_two_cheap_pieces_stop_the_loop(monkeypatch):
    x = M(0, 6) | M(Fraction(13, 2), Fraction(33, 2)) | MOD_HUGE  # [0, 6] and [6.5, 16.5] (exactly 10 wide, so not wide): [6.5, 10) + [0, 6.5]
    calls = count_boxes(monkeypatch)
    out, _ = run_mod(x, 10, True)
    early = len(calls)
    calls.clear()
    ref, _ = run_mod(x, 10, False)
    assert out == ref
    assert x % 10 == M(0, 10, end_closed=False)
    assert 0 < early < len(calls)


def test_mod_a_negative_scalar_has_its_range_on_the_other_side():
    x = M(0, Fraction(21, 2)) | M(10 ** 50, 10 ** 50 + 1)
    assert x % -10 == M(-10, 0, start_closed=False)
    assert run_mod(x, -10, True) == run_mod(x, -10, False)


def test_mod_an_open_piece_exactly_one_period_wide_is_not_wide():
    # (0, 10) % 10 misses the residue 0: the bound must be strict
    y =M(0, 10, start_closed=False, end_closed=False) | M(10 ** 30 + 1, 10 ** 30 + 2)
    assert 0 not in (y % 10)
    assert run_mod(y, 10, True) == run_mod(y, 10, False)


def test_mod_with_a_float_takes_the_reference_path(monkeypatch):
    x = M(0.0, 10.5) | M(10 ** 30, 10 ** 30 + 1)
    calls = count_boxes(monkeypatch)
    run_mod(x, 10, True)
    early = len(calls)
    calls.clear()
    run_mod(x, 10, False)
    assert early == len(calls)  # nothing skipped: a rounded end keeps its flag
    assert run_mod(x, 10, True) == run_mod(x, 10, False)


def test_divmod_quotient_is_never_shortened(monkeypatch):
    # the quotient set needs the integers of every piece, so a piece the remainder skips still gives its quotient
    x = M(0, Fraction(21, 2)) | M(10 ** 40, 10 ** 40 + 1)
    q, r = divmod(x, 10)
    assert r == M(0, 10, end_closed=False)
    assert 10 ** 39 in q and 0 in q and 1 in q
    assert run_mod(x, 10, True, True) == run_mod(x, 10, False, True)


@pytest.mark.parametrize('m', [math.inf, -math.inf])
def test_mod_by_an_infinite_scalar_is_not_a_period(m):
    # x % -inf is x for x <= 0 and -inf above: the "range" (-inf, 0] is never covered, whatever the pieces reach
    for x in (M(-math.inf, -2, start_closed=False, end_closed=False) | M(-2, -1, start_closed=False, end_closed=False),
              M(-3, 0) | M(1, 2) | M(5, 6), M(0, 1) | M(-3, -2) | M(5, 6), M(-3, 0, end_closed=False) | M(0, 1) | M(5, 6)):
        assert run_mod(x, m, True) == run_mod(x, m, False)
        assert run_mod(x, m, True, True) == run_mod(x, m, False, True)


@pytest.mark.parametrize('m', [10, -10, Fraction(1, 3)])
def test_mod_a_half_infinite_piece_is_wide(m):
    for x in (M(-math.inf, 5, start_closed=False) | M(7, 8), M(7, 8) | M(10 ** 30, math.inf, end_closed=False),
              M(-math.inf, math.inf, start_closed=False, end_closed=False)):
        assert run_mod(x, m, True) == run_mod(x, m, False)


def test_two_warned_ends_do_not_vouch_for_each_other(monkeypatch):
    # sin over [0.1, 2] is [0.0998, 1] (warns, naming 0.0998) and over [3, 5] is [-1, 0.141] (warns, naming 0.141): each end
    # lies inside the other piece, so each would cover the other's warning; but both are uncertain by an ulp, so both stay
    fake_warning(monkeypatch)
    x = M(Fraction(1, 10), 2) | M(3, 5)
    new, new_warnings = run(x, 'sin', True)
    ref, ref_warnings = run(x, 'sin', False)
    assert repr(new._cuts) == repr(ref._cuts)
    assert len(ref_warnings) == 2 and new_warnings == ref_warnings
    pieces = [[(0.1, True, 1, True)], [(-1, True, 0.2, True)]]  # the helper itself: each end is inside the other piece
    assert periodic.end_is_covered(pieces, 0) is True and periodic.end_is_covered(pieces, 1) is True
    assert periodic.end_is_covered(pieces, 0, {0, 1}) is False and periodic.end_is_covered(pieces, 1, {0, 1}) is False


def test_the_capture_touches_no_process_wide_warnings_filter(monkeypatch):
    # IV-19: warnings.catch_warnings / simplefilter mutate the filters of every thread; the held warnings are recorded
    # through `applicator.recorded` (a ContextVar) instead
    fake_warning(monkeypatch)

    def boom(*a, **k):
        raise AssertionError('a process-wide warnings filter was touched')

    x = M(Fraction(1, 2), 2) | M(5, 6) | M(10 ** 30, 10 ** 30 + 1)
    with pytest.warns(PrecisionLimitWarning):
        before = list(warnings.filters)
        monkeypatch.setattr(warnings, 'catch_warnings', boom)
        monkeypatch.setattr(warnings, 'simplefilter', boom)
        out = x.sin()
        monkeypatch.undo()
        fake_warning(monkeypatch)
        assert list(warnings.filters) == before
    assert out is not None


class Counted(Fraction):
    """an end that counts the comparisons made with it"""
    compared = 0

    def _count(name):
        def compare(self, other):
            Counted.compared += 1
            return getattr(Fraction, name)(self, other)
        return compare
    __lt__, __gt__, __le__, __ge__, __eq__ = map(_count, ('__lt__', '__gt__', '__le__', '__ge__', '__eq__'))
    __hash__ = Fraction.__hash__


def test_the_cover_check_is_linear_in_the_pieces():
    """IV-97: pieces that reach both ends of the range and never meet: each new one was compared with every pair of
    those before it, so `% 1` of 1000 pieces took 28 s and the reference 0.1 s"""
    def compared(n):
        source = [(2 * k, True, 2 * k + 1, True) for k in range(n)]

        def image(p):  # by turns [9/10, 1), a hair longer each time, and [0, 1/20]
            k = p[0] // 2
            if k % 2:
                return [(Counted(0), True, Counted(1, 20) + Fraction(k, 10 ** 6), True)]
            return [(Counted(9, 10) - Fraction(k, 10 ** 6), True, Counted(1), False)]
        Counted.compared = 0
        out, _, _ = periodic.sorted_early_exit(source, lambda p: [tuple(map(as_counted, q)) for q in image(p)],
                                               (0, True, 1, False), 1)
        assert len(out) == n
        return Counted.compared

    def as_counted(v):
        return v if isinstance(v, bool) else Counted(v)
    assert compared(400) <= 1.2 * 4 * compared(100)  # it was about 60 times as many


@settings(max_examples=300, deadline=None)
@given(mapped=st.lists(st.tuples(st.booleans(), st.integers(0, 6), st.booleans()), max_size=8))
def test_the_loop_stops_at_the_first_pair_that_meets(mapped):
    """the two outermost ends decide what every pair of a top and a bottom did"""
    images = [(v, closed, 6, True) if top else (0, True, v, closed) for top, v, closed in mapped]
    images = [(lo, lc or lo == hi, hi, hc or lo == hi) for lo, lc, hi, hc in images]
    source = [(10 * k, True, 10 * k, True) for k in range(len(images))]
    order = sorted(source, key=periodic.cost_key)
    out, _, per_piece = periodic.sorted_early_exit(source, lambda p: [images[order.index(p)]], (0, True, 6, True), 7)

    def meets(seen):
        tops, bottoms = [q for q in seen if q[2:] == (6, True)], [q for q in seen if q[:2] == (0, True)]
        return any(t[0] < b[2] or t[0] == b[2] and (t[1] or b[3]) for t in tops for b in bottoms)
    stop = next((n for n in range(1, len(images) + 1) if meets(images[:n])), len(images))
    assert out == images[:stop] and len(per_piece) == stop


@pytest.mark.parametrize('cls', [M, OM])
def test_many_pieces_that_never_meet_give_the_reference(cls):
    x = cls.from_pieces([(2 * k + Fraction(9, 10), 2 * k + Fraction(21, 20)) for k in range(150)])  # each goes round 1
    assert x % 1 == cls.parse('{ [0, 1/20] , [9/10, 1) }')
    y = cls.from_pieces([(1.52 + 3.14159265 * k, 1.62 + 3.14159265 * k) for k in range(150)])
    same(y, 'sin')
