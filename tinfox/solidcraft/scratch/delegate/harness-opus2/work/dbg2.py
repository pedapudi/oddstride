import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
kin,refs,raw=installed_segments()
legs=sys.argv[1].split(','); names=sys.argv[2].split(',')
for s in route.static(kin):
    if s.leg in legs and any(n in s.name for n in names):
        p=station_samples(s.sections)
        print(s.name,round(s.envelope_diameter,2),[round(getattr(x,'radius',math.inf),2) for x in s.sections])
        for x in p[::max(1,len(p)//10)]:
            a,ss,r=polar(s.leg,x); print('   a %6.1f s %6.1f r %5.1f'%(math.degrees(a),ss,r))
