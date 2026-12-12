import numpy as np
d=np.load('envelope.npz')
for leg in ('FL','FR'):
    P=d['P'+leg]; print(leg)
    ac=-180+2*np.arange(P.shape[1])+1; rc=2*np.arange(P.shape[2])+1
    for s in range(0,262,10):
        i=s//2; o=P[max(i-1,0):i+2].any(0)
        row=[]
        for r0,r1 in ((0,44),(44,60),(60,80),(80,100),(100,120),(120,160)):
            k=(rc>=r0)&(rc<r1); a=ac[o[:,k].any(1)]
            if len(a)==0: row.append(f'r{r0}-{r1}: ---      '); continue
            # angular set may wrap; report occupied arcs compactly
            occ=np.zeros(180,bool); occ[(a+180-1)//2]=True
            if occ.all(): row.append(f'r{r0}-{r1}: full     '); continue
            # rotate so that a free bin is at index 0
            f=np.argmin(occ); ro=np.roll(occ,-f); idx=np.nonzero(ro)[0]
            lo=-180+2*((idx[0]+f)%180); hi=-180+2*((idx[-1]+f)%180)+2
            row.append(f'r{r0}-{r1}:{lo:5d}..{hi:4d}')
        print(f's{s:4d} '+' '.join(row))
