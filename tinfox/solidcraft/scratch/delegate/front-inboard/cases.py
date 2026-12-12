"""Max roll travel Q (each way) an inboard fold supports, per spacing d, with the N2 nose as an obstacle;
end frame as built and with the end frame treated as relievable. Free arc = Q + land 5 + D/R."""
import sys, json, math, numpy as np
sys.path.insert(0,'scratch/delegate/front-inboard')
import fold2
from fold2 import search, grids
from nosegrid import nose_grid
out={}
import os
ZMIN=float(os.environ.get('ZMIN','-1e9'))
for dw in map(int,sys.argv[1:]):
    m,_=grids(dw); ng=None   # nose now in the body maps (real N2b mesh)
    for skip in ((),('EndFrame',)):
        lo,hi=20.,100.; best=None
        while hi-lo>2:
            mid=(lo+hi)/2; fold2.Q=mid
            _,res=search(dw,extra=ng,skip=skip,first=True,zmin=ZMIN)
            if res: lo=mid; best=res[0]
            else: hi=mid
        fold2.Q=62.; _,res=search(dw,extra=ng,skip=skip,zmin=ZMIN)
        key=f'{dw}_{"relief" if skip else "asbuilt"}'
        top=sorted(res,key=lambda r:-r['low_z'])
        out[key]=dict(Qmax=lo,example=best,n62=len(res),above62=sum(r['above'] for r in res),best62=top[:3])
        print(key,'Qmax ~%.0f'%lo,'| at 62: feasible',len(res),'above',out[key]['above62'],'| highest',top[0] if top else None,flush=True)
json.dump(out,open('scratch/delegate/front-inboard/cases_z%s_'%os.environ.get('ZMIN','all')+'_'.join(sys.argv[1:])+'.json','w'),indent=1,default=float)
