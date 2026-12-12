import numpy as np, matplotlib, sys; matplotlib.use('Agg'); import matplotlib.pyplot as plt
W='scratch/delegate/front-inboard/'; dw=int(sys.argv[1])
m=np.load(W+f'maps_{dw}.npz'); rs=np.load('scratch/delegate/harness-opus2/work/rollspace_FL.npz')
ab,sb,rb=m['ab'],m['sb'],m['rb']
AL=(100,120,140,160,180,200,220,240)
fig,axs=plt.subplots(2,4,figsize=(24,11))
body=np.zeros_like(m['legs'])
for n in m['names']: body|=m['b_'+n]
for a,al in zip(axs.flat,AL):
    i=int(((al+180)%360)//4)
    def show(G,c,lw=1):
        a.contour(sb[:-1]+1,rb[:-1]+1,G[i].T.astype(float),[.5],colors=c,linewidths=lw)
    img=np.ones((len(rb)-1,len(sb)-1,3))
    img[body[i].T]=[.55,.4,.7]; img[m['legs'][i].T&~body[i].T]=[.8,.8,.8]; img[m['legsR'][i].T]=[.6,.85,.6]
    a.imshow(img,origin='lower',extent=[sb[0],sb[-1],rb[0],rb[-1]],aspect='auto')
    show(rs['occ_car'],'b',1.5); show(rs['occ_legC'],'r')
    for n in m['names']:
        O=m['b_'+n][i]
        if O.sum()>3: I=np.argwhere(O); a.annotate(n,(sb[I[len(I)//2,0]],rb[I[len(I)//2,1]]),fontsize=6)
    yc=68+dw; import math
    if math.cos(math.radians(al))<0: a.axhline(-(yc-1.175-3.61)/math.cos(math.radians(al)),color='k',ls=':')
    a.set_title(f'd {dw} alpha {al}: purple body, grey FL leg sweep, green FR, blue carrier (car frame), red rel. carrier, dotted = y 0 limit')
    a.set_xlim(120,248); a.set_ylim(30,110); a.set_xlabel('s = x'); a.set_ylabel('r'); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig(W+f'sr_{dw}.png',dpi=60)
