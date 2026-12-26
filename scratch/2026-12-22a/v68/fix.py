from common import *
def _f(end,box_end,past):
    if past:
        if isinstance(box_end.value,float) or box_end.value==end.value: return box_end
        return Cut(end.value, Side.BELOW if box_end<end else Side.ABOVE)
    return box_end if box_end==end and isinstance(end.value,float) else end
N._further=_f
