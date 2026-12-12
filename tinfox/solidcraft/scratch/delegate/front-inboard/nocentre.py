import sys, numpy as np
sys.path.insert(0,'scratch/delegate/front-inboard')
import fold2
from fold2 import search, grids
from nosegrid import nose_grid
orig=fold2.bands
fold2.bands=lambda m,body,R,e,dw,ymin=1.175,extra=None: orig(m,body,R,e,dw,ymin=-1e9,extra=extra)
dw=int(sys.argv[1]); m,_=grids(dw); ng=nose_grid(m,dw)
for skip in ((),('EndFrame',)):
    lo,hi=20.,100.; best=None
    while hi-lo>2:
        mid=(lo+hi)/2; fold2.Q=mid; _,res=search(dw,extra=ng,skip=skip,first=True)
        if res: lo,best=mid,res[0]
        else: hi=mid
    print(dw,skip,'no centre plane: Qmax ~%.0f'%lo,best)
fold2.Q=62.
for skip in ((),('EndFrame',)):
    _,res=search(dw,extra=ng,skip=skip)
    print(skip,'Q62 feasible',len(res))
    for r in sorted(res,key=lambda r:-r['low_z'])[:3]: print('   ',{k:(round(float(v),1) if not isinstance(v,(bool,int)) else v) for k,v in r.items()})
    import collections; print('   sF values',sorted(collections.Counter(r['sF'] for r in res).items())[:20])
