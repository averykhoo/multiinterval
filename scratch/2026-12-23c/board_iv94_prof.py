import cProfile, pstats, warnings, sys
warnings.simplefilter('ignore')
from multiinterval import MultiInterval as M
from multiinterval.reverse import sin_rev
x = M.parse('(-1e300, 1e300)')
pr = cProfile.Profile(); pr.enable(); sin_rev(M(0.5), x); pr.disable()
pstats.Stats(pr).sort_stats('cumulative').print_stats(22)
