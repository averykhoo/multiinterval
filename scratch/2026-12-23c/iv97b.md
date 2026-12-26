# IV-97 part B: proposed CHANGELOG entries

- `MultiInterval.from_pieces` of an item that is no `(lo, hi)`, `(lo, hi, lo_closed)` or `(lo, hi, lo_closed, hi_closed)` raises a `TypeError` that names these shapes; it was `checked_piece() missing 1 required positional argument: 'hi'` or the like. The three-field form was accepted before and is now documented (IV-97).
- type checkers see the class of a computed value: the constructors, operators, methods and parts of an `OutwardMultiInterval` are typed as one, so `(OutwardMultiInterval(1) + 1).rounded()` passes; they were typed `MultiInterval`. Nothing changes at runtime (IV-97).
- type checkers and editors see the 29 elementary functions of `DecoratedInterval` (`sin`, `sqrt`, ...), and accept `ieee1788.Interval(1, 2, 'com')`, a decoration by its name (IV-97).
- every error of `MultiInterval.parse` shortens a long text, and a stray closing bracket after an item is `unexpected '}'` instead of a missing separator (IV-97).
- the `OverflowError` for an end past `timedelta`'s or a naive `datetime`'s range no longer mentions a display zone, which neither has (IV-97).
- the docs say which functions a `Dual` does not have (`atan2`, `hypot`, `fma`, `minimum`, `maximum`, ...) and what the third field of `size` counts; the package has the `Typing :: Typed` classifier (IV-97).

(43, 44, 45, 47, 48 are tooling: no entry.)

# notes

- 28: `Self` on everything that returns `self._wrap(...)`. the 11 reflected wrappers of OutwardMultiInterval keep their
  bodies (`super()` would need no ignores, but changes the MRO path for a diamond subclass), so they carry `pyrefly: ignore`.
- FOLLOW-UP, solver.py (the other builder's file): pyrefly now infers `work` in `newton` as a list of OutwardMultiInterval
  tuples and reports 4 appends. not a bug; baselined in tools/pyrefly-baseline.json. once the branches meet:
  `work: list[Tuple[MultiInterval, bool, int]] = [...]` there clears all 4 (checked in a copy: mypy and pyrefly 0 errors),
  then regenerate the baseline.
- 45: green() passes over MOVED and INTERRUPTED rows; FAILED and INCONSISTENT still count. `status` shows both rows.
- 43 with 45: a forced fuzz that is MOVED leaves the earlier green standing, so prepush now exits 1 if any run it made
  did not pass, whatever the ledger says.
- 44: the Windows default of PYTHON stays (a silent fall back to another python would run the wrong env); only the message.
- 48: comments only. a macos run cancelled for want of a runner still makes ci_watch exit 1, and the header now says so.
- 41: `[2,1]`'s message without the `cannot parse` prefix (the finding's "also seen") left as it is.
