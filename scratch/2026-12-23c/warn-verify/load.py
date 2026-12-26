import sys, os
HERE=os.path.dirname(os.path.abspath(__file__))
def use(which):
    sys.path.insert(0, os.path.join(HERE, which))
    import multiinterval
    assert multiinterval.__file__.startswith(os.path.join(HERE, which)+os.sep), multiinterval.__file__
