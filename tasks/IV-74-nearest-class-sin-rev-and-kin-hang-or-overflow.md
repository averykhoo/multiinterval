---
type: Task
id: IV-74
title: 'Nearest class: sin_rev and kin hang or overflow on far x; atan2 shows a hole at pi/2 on a float half-line'
brief: 'atan2: equal sets give different results; outward results must not change'
pri: NEXT
state: closed
deps: []
source: session 2026-12-22a
created: 2026-12-22
moved: 2026-12-22a
updated: 2026-12-22a
status: deprecated
closed: 2026-12-22a
---

Found by the bug hunt of session 2026-12-22a, each confirmed by a second agent at 0117f7b (nearest class only; outward is right in all three).

1. sin_rev/cos_rev/tan_rev never return (infinite loop) for a float c in MultiInterval when x lies between two far-out neighbouring doubles, or past the largest double.

   Cause: multiinterval/reverse.py:589, the `while True` in _periodic_hull's walk. To nearest, every branch rounds onto a double outside the open part, so `found` stays empty. _leap (reverse.py:603) tests a ray running to infinity, so it lands on a branch already past the part's other end and k then moves away for ever.

   Fix tried or proposed: Bound the walk: after _leap, try a few branches (I used 4), then return empty, and have _periodic_hull return kernel.EMPTY when either walk is empty. _keep_squeezed then adds the points. Prototyped by monkeypatch: all three ops gave {[1e+20], [1.0000000000000002e+20]}, the same shape at 1e300, {[MAX], [inf]} and {[-inf], [-MAX]}; the wide controls (0.5, 1e20) and (1e20, inf) were unchanged. An exact x between two doubles gives its own exact ends as points (_keep_squeezed's documented inexactness for non-double ends), not the doubles. The test suite was not run on the prototype.

2. sin_rev/cos_rev/tan_rev raise OverflowError for a float c in MultiInterval when x has an exact end past the double range.

   Cause: multiinterval/reverse.py:255, _around calls math.nextafter(float(v), toward) and float() overflows on a huge int or Fraction. Only the periodic ops reach it (x_given=True).

   Fix tried or proposed: In _around, replace float(v) by round_rational(v, NEAREST), which gives +-inf past the doubles. Do not use math.copysign(inf, v): it overflows as well. With an equivalent clamp plus the hang fix, the calls returned. Caveat: the answer for [B, B+50] is then the exact ends [B] and [B+50], not the reporter's [inf], because _keep_squeezed keeps x's own ends. Giving [inf] also needs _keep_squeezed to round an exact end of a missed piece to nearest. That is a small separate choice; D-26 read strictly favours [inf].

3. atan2 to nearest treats some all-float boxes as exact: a hole appears at pi/2 inside a connected range, and ends are not the nearest double.

   Cause: multiinterval/functions.py:698, _angle_box takes as_float from the ends of each sign part. After _sign_parts, a part like (0, inf) x [0] or [0] x [-inf, 0) has only the ends 0 and +-inf, so it counts as exact and gets the open directed enclosure.

   Fix tried or proposed: Decide as_float in atan2 (functions.py:610) from the original pair of pieces, any(is_float(v) for the four ends of box[0] and box[1]), and pass it to _angle_box. Per pair is narrower than pow_'s whole-operand rule, so all-exact pairs stay exact. Forcing as_float on for the reporter's cases gave (0.0, 3.141592653589793) and [-3.141592653589793, 3.141592653589793], and left the 7 outward results I compared unchanged. Test-suite effect not checked.

## Log

- 2026-12-22a (claude-code/claude-opus-5-6): closed: all three fixed; a second agent found no lost solution in 2080 periodic cases (62,000 solutions) and 4000 atan2 pairs, outward unchanged
  residual risk: RISK-23
