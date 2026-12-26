import math
def kinds(ps):
    s={isinstance(e,float) for p in ps for e in p[:2] if not math.isinf(e)}
    return 'none' if not s else 'mixed' if len(s)==2 else 'float' if True in s else 'exact'
