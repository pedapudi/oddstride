import numpy as np, matplotlib, sys; matplotlib.use('Agg'); import matplotlib.pyplot as plt
W='scratch/delegate/front-inboard/'; dw=int(sys.argv[1])
m=np.load(W+f'maps_{dw}.npz'); rs=np.load('scratch/delegate/harness-opus2/work/rollspace_FL.npz')
ab,sb,rb=m['ab'],m['sb'],m['rb']; h=3.61
def band(G,r0,r1): k=(rb[1:]>r0)&(rb[:-1]<r1); return G[:,:,k].any(2)
Rs=(46,52,58,64,70,76)
fig,axs=plt.subplots(2,3,figsize=(22,12))
names=list(m['names']); cm=plt.get_cmap('tab20')
for a,R in zip(axs.flat,Rs):
    lo,hi=R-h-2.35,R+h+2.35
    img=np.ones((len(ab)-1,len(sb)-1,3))
    img[band(m['legs'],lo,hi)]=[.75,.75,.75]
    img[band(m['tuck'],lo,hi)]=[1,.75,.4]
    for i,n in enumerate(names):
        O=band(m['b_'+n],R-h,R+h+.35); img[O]=cm(i%20)[:3]
    car=band(rs['occ_car'],R-h,R+h+.35); lc=band(rs['occ_legC'],lo,hi)
    a.imshow(img.transpose(1,0,2),origin='lower',extent=[ab[0],ab[-1],sb[0],sb[-1]],aspect='auto')
    a.contour((ab[:-1]+2),(sb[:-1]+1),car.T.astype(float),[.5],colors='b',linewidths=.8)
    a.contour((ab[:-1]+2),(sb[:-1]+1),lc.T.astype(float),[.5],colors='r',linewidths=.8)
    a.set_title(f'd {dw}: R {R} (body colours, grey legs world, orange tucks, blue carrier, red thigh rel. carrier)')
    a.set_xlabel('alpha'); a.set_ylabel('s=x'); a.set_ylim(100,248)
    for i,n in enumerate(names):
        O=band(m['b_'+n],R-h,R+h+.35)
        if O.any():
            ii,jj=np.argwhere(O)[len(np.argwhere(O))//2]; a.annotate(n,(ab[ii],sb[jj]),fontsize=6)
plt.tight_layout(); plt.savefig(W+f'devmap_{dw}.png',dpi=65)
