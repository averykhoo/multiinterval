import sys; sys.path.insert(0,sys.path[0]+'/new')
import warnings; warnings.simplefilter('ignore')
import tests.test_mixed_operand_ends as T
from hypothesis import given,settings,HealthCheck,seed
f=T.test_each_end_is_exact_or_the_exact_end_rounded.hypothesis.inner_test
@seed(68)
@settings(max_examples=12000,deadline=None,database=None,suppress_health_check=list(HealthCheck))
@given(a=T.mixed_tuples,b=T.mixed_tuples)
def t(a,b): f('mod',False,a,b,())
t(); print('hyp ok')
