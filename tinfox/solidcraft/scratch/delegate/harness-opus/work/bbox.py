import sys
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments
kin,refs,raw=installed_segments()
w=route.world(kin,raw)
for n,(o,v,f) in w.items():
    if any(n.startswith(p) for p in sys.argv[1:]):
        print(n,o,v.min(0).round(2),v.max(0).round(2),len(v))
