import inspect, multiinterval as m
from multiinterval import ieee1788
for n in ['derivative','gradient','jacobian','newton','solve','Root','RootBox','sum_','dot','sqr_rev','mul_rev','sin_rev','pow_rev1','pown_rev','nums_to_interval','text_to_interval','set_dec']:
    o=getattr(m,n)
    try: print(n, inspect.signature(o))
    except Exception as e: print(n, e)
    print('   ', (o.__doc__ or '')[:700].replace('\n','\n    '))
print([n for n in dir(m.MultiInterval) if not n.startswith('_')])
print([n for n in dir(m.Dual) if not n.startswith('_')])
print([n for n in dir(m.DecoratedInterval) if not n.startswith('_')])
print([n for n in dir(ieee1788) if not n.startswith('_')])
