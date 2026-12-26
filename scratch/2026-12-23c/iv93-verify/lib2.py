import sys,os,random,math,warnings,time,collections
which=sys.argv[1]
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),which); sys.path.insert(0,root)
import multiinterval as mi
assert mi.__file__.startswith(root+os.sep)
warnings.simplefilter('ignore'); M=mi.MultiInterval
