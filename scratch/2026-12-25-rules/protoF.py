"""prototype of IV-103: MultiInterval(1) == 1 -> True, hash of a point = hash of its value. a pytest plugin (-p protoF)."""
from numbers import Real
from multiinterval import MultiInterval, kernel

_eq, _ne, _hash = MultiInterval.__eq__, MultiInterval.__ne__, MultiInterval.__hash__

def _as_set(self, other):
    if isinstance(other, MultiInterval):
        return other
    if isinstance(other, Real) and not isinstance(other, bool):
        if other != other:
            return None
        try:
            return type(self)(other)
        except Exception:
            return None
    return None

def __eq__(self, other):
    o = _as_set(self, other)
    return NotImplemented if o is None else self._cuts == o._cuts

def __ne__(self, other):
    o = _as_set(self, other)
    return NotImplemented if o is None else self._cuts != o._cuts

def __hash__(self):
    c = self._cuts
    if len(c) == 2 and c[0].value == c[1].value:
        return hash(c[0].value)
    return hash(c)

def install():
    MultiInterval.__eq__, MultiInterval.__ne__, MultiInterval.__hash__ = __eq__, __ne__, __hash__
def uninstall():
    MultiInterval.__eq__, MultiInterval.__ne__, MultiInterval.__hash__ = _eq, _ne, _hash
install()
