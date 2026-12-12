import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
import os; os.environ['OPUS2_REAR']='1'
from loop import *
activate()
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
for n,(oid,V,F) in w.items():
    if oid==0 and V[:,0].min()<-60:
        print('%-30s x %7.1f..%7.1f y %7.1f..%7.1f z %6.1f..%6.1f'%(n,V[:,0].min(),V[:,0].max(),V[:,1].min(),V[:,1].max(),V[:,2].min(),V[:,2].max()))
print([n for n,(o,V,F) in w.items() if o==w['Carrier (3)'][0]])
