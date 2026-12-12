import numpy as np
d=np.load('distmap2.npz'); Y=d['Y']; Z=d['Z']; RY=78
for G in (5.25,2.0):
  print('guard',G)
  print(' X   | wall Y at Z=40 50 60 80 100 | top: maxZ of occ for Y<=100 / <=90 | keel: Z at Y=0 20 40 55 | r_free around axis')
  for x in ['15','30','45','60','75','90','110','130','145','160','180','200','220','240','260','270','280','290','300']:
    m=d[x]; occ=m<G
    def wally(z):
        i=np.argmin(abs(Z-z)); row=occ[i]; j=np.nonzero(row)[0]; return Y[j[0]] if len(j) else None
    def keelz(y):
        j=np.argmin(abs(Y-y)); col=occ[:,j]; i=np.nonzero(col&(Z<0))[0]; return Z[i[-1]] if len(i) else None
    def topz(yl):
        k=Y<=yl; sub=occ[:,k]; i=np.nonzero(sub.any(1))[0]; return Z[i[-1]] if len(i) else None
    YY,ZZ=np.meshgrid(Y,Z); r=np.hypot(YY-RY,ZZ); rf=r[occ].min() if occ.any() else None
    print(f'{x:>4} | '+' '.join(f'{str(wally(z)):>6}' for z in (40,50,60,80,100))+' | '+f'{str(topz(100)):>6} {str(topz(90)):>6}'+' | '+' '.join(f'{str(keelz(y)):>6}' for y in (0,20,40,55))+f' | {rf:.1f}')
