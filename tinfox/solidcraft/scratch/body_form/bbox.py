import sys, cadquery as cq
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
for p in sys.argv[1:]:
    try:
        s=cq.importers.importStep(p).val()
        if s is None: print(p,'EMPTY'); continue
    except Exception as e:
        print(p,'ERR',e); continue
    b=Bnd_Box(); BRepBndLib.AddOptimal_s(s.wrapped,b,False,False)
    print(f"{p.split('/')[-1]:40s}", ' '.join(f'{v:8.1f}' for v in b.Get()), f'""')
