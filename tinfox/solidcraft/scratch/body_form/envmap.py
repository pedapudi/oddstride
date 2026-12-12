import numpy as np
W='/home/sunil/git/oddstride/tinfox/solidcraft/scratch/delegate/harness-opus2/work/'
for leg in ['FL','RL']:
    d=np.load(W+f'rollspace_{leg}.npz')
    ab,sb,rb=d['ab'],d['sb'],d['rb']; occ=d['occ_legW']
    print(leg, occ.shape, 'ab',ab[0],ab[-1],'sb',sb[0],sb[-1],'rb',rb[0],rb[-1])
    ac=(ab[:-1]+ab[1:])/2; rc=(rb[:-1]+rb[1:])/2
    for s0 in range(60,250,10):
        j=np.searchsorted(sb,s0)-1
        o=occ[:,max(j-1,0):j+2,:].any(1)   # +-2mm
        # for each r band, max alpha occupied (in the upper half alpha 0..180), and min alpha in lower
        line=[]
        for r0 in (30,45,60,75,90,105,120):
            k=(rc>=r0-7.5)&(rc<r0+7.5)
            a=ac[o[:,k].any(1)]
            up=a[(a>-10)&(a<=180)]; 
            line.append(f'r{r0}:{up.max() if len(up) else None}')
        print(s0,' '.join(line))
