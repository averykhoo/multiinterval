import warnings
from multiinterval import MultiInterval as M, OutwardMultiInterval as O
from multiinterval.autodiff import derivative as D
for name, f in [('exp(1000+x*1e-400)', lambda x: (1000 + x*1e-200*1e-200).exp()), ('exp(700+..)', lambda x: (700 + x*1e-200*1e-200).exp()),
                ('x*1e-400*1e300', lambda x: x*1e-200*1e-200*1e300), ('exp(1000+x*0)', lambda x: (1000 + x*0).exp()),
                ('exp(1000+x*1e-200) realistic?', lambda x: (1000 + x*1e-200).exp())]:
    for cls in (M, O):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always'); r = D(f, cls(1.0))
        print(name, cls.__name__[0], r, sorted({x.category.__name__ for x in w}))
