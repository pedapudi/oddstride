import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
kin,refs,raw=installed_segments()
print(list(kin.occ.items())[:40])
for lab,q in poses(kin,refs,True):
    if isinstance(lab,str): print(lab,q)
