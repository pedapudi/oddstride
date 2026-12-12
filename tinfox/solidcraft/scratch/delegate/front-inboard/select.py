"""Compact above-axis placements at Q 62: smallest R, then shortest e, then highest lowest point; end frame as built."""
import sys, json, numpy as np
sys.path.insert(0,'scratch/delegate/front-inboard')
import fold2
from fold2 import search
out={}
for dw in map(int,sys.argv[1:]):
    for skip in ((),('EndFrame',)):
        _,res=search(dw,skip=skip,zmin=0.)
        res.sort(key=lambda r:(r['R'],r['e'],-r['low_z']))
        key=f'{dw}_{"relief" if skip else "asbuilt"}'; out[key]=res[:10]
        print(key,len(res)); [print('   ',{k:(round(float(v),1) if not isinstance(v,(bool,int)) else v) for k,v in r.items()}) for r in res[:4]]
json.dump(out,open('scratch/delegate/front-inboard/select_'+'_'.join(sys.argv[1:])+'.json','w'),indent=0,default=float)
