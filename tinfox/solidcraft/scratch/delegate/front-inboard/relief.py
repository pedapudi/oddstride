import sys, numpy as np, json
sys.path.insert(0,'scratch/delegate/front-inboard')
from fold2 import *
for dw in (0,10):
    for skip in (('EndFrame',),('EndFrame','RollHousing','RollRetainer','RollHousing (2)','RollRetainer (2)')):
        m,res=search(dw,skip=skip)
        print(dw,skip,'feasible',len(res),'above',sum(r['above'] for r in res), 'best low_z', max([r['low_z'] for r in res],default=None))
        if res:
            r=max(res,key=lambda r:r['low_z']); print('   ',r)
