import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
kin,refs,raw=installed_segments()
for s in route.static(kin):
    if s.frame not in ('rollfixed','body','fixed'): continue
    p=station_samples(s.sections)
    if p[:,0].max()<60: continue
    print('%-28s %-5s %-9s D %.2f x %6.1f..%6.1f y %6.1f..%6.1f z %6.1f..%6.1f'%(s.name,s.leg,s.frame,s.envelope_diameter,p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max(),p[:,2].min(),p[:,2].max()))
