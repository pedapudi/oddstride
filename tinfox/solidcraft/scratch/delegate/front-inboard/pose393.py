import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
kin,refs,raw=installed_segments()
for i,(lab,q) in enumerate(poses(kin,refs,True)):
    if lab in (393,67,430,'393','67'): print(i,lab,q['FL'],q['FR'])
