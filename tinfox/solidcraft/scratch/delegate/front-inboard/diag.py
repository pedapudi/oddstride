import numpy as np, math, sys, collections
sys.path.insert(0,'scratch/delegate/front-inboard')
from fold2 import *
dw=int(sys.argv[1]); m,body=grids(dw); sb=m['sb']
cnt=collections.Counter(); near=[]
for R in np.arange(50.,90.,2.):
    for e in (13.35,20.):
        bd=bands(m,body,R,e,dw); n=int(math.ceil(e))
        for jF in range(len(sb)-1-n):
            if sb[jF]<150: continue
            for g in (1,-1):
                for B0 in np.arange(90,272,4.):
                    bad=check(m,bd,R,e,B0,g,jF,jF+n); k=tuple(x for x,v in bad.items() if v)
                    cnt[k]+=1
                    if len(k)==1: near.append((k,R,e,sb[jF]+1,g,B0))
print(cnt.most_common(12))
c2=collections.Counter(x[0] for x in near); print(c2)
for k in c2:
    xs=[x for x in near if x[0]==k]; print(k, xs[:3], 'R range',min(x[1] for x in xs),max(x[1] for x in xs),'B0',min(x[5] for x in xs),max(x[5] for x in xs))
