import sys, numpy as np
sys.path.insert(0,'scratch/harness'); import meshlib
s,B=meshlib.load(sys.argv[1] if len(sys.argv)>1 and not sys.argv[1].replace('.','').isdigit() else '6219bab4d4534133-chord0.05')
xs=[float(a) for a in sys.argv[1:] if a.replace('.','').replace('-','').isdigit()]
Y=np.arange(-4,112,4.0); Z=np.arange(-64,64,4.0)
for x in xs:
    P=np.array([(x,y,z) for z in Z[::-1] for y in Y])
    lab=np.full(len(P),'.',dtype='<U1')
    for b in B:
        m=b['mesh']; lo,hi=m.bounds
        if lo[0]>x or hi[0]<x: continue
        sel=np.all((P>=lo)&(P<=hi),axis=1)
        if not sel.any(): continue
        inside=m.contains(P[sel]); idx=np.nonzero(sel)[0][inside]
        lab[idx]=str(b['name'])[0]
    print(f'X={x}  cols Y {Y[0]}..{Y[-1]} step 4; rows Z {Z[-1]}..{Z[0]}')
    for i,z in enumerate(Z[::-1]):
        print(f'{z:5.0f} '+''.join(lab[i*len(Y):(i+1)*len(Y)]))
