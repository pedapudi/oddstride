"""Print the follow-up 13 candidate's segments (standing) for one leg pair."""
import sys,os
sys.path.insert(0,'build/chassis_d_upper_release')
os.chdir('.')
import candidate  # applies the candidate patches
import route, numpy as np, math
from datum import *
from segment_check import installed_segments
kin,refs,raw=installed_segments()
q={leg:(0.,30.,-60.) for leg in LEGS}
T=kin.deltas(q)
segs=route.static(kin,'anchors')+tuple(route.flex(kin,q,T,'anchors'))
for s in segs:
    if s.leg not in sys.argv[1:]: continue
    a,b=endpoints(s.sections)
    print(f"{s.name:38s} {s.frame:9s} {np.round(a,1)} -> {np.round(b,1)} L={s.length:6.1f} D={s.envelope_diameter:.2f} R={s.radius:.2f}/{s.required_radius:.2f} cond={s.conductors}")
