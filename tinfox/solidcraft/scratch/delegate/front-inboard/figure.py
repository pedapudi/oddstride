"""renders/front_inboard_space.png: front view (Y-Z) at the front roll housings, today and +10 mm per side."""
import sys, numpy as np, trimesh, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
sys.path.insert(0,'scratch/delegate/front-inboard'); from foldgeo import fold
W='scratch/delegate/front-inboard/'
d=np.load(W+'section.npz'); yb,zb,xb=d['yb'],d['zb'],d['xb']
NOSE=trimesh.sample.sample_surface(trimesh.load(W+'nose.stl'),300000)[0]
STACK=('RollHousing','RollRetainer','FLrollfixed','FRrollfixed','VendorMotorF')
COL={'EndFrame':'#8c7bb8','Stack':'#9db4c0','Nose':'#c9c3a8'}
cases=[(0,dict(R=64,e=13.35,sF=185,g=-1,B0=138),'Today (roll axes at Y ±68): best inboard attempt R64 - fails'),
       (10,dict(R=70,e=13.35,sF=185,g=-1,B0=142),'+10 mm per side (Y ±78): inboard fold R70 - passes')]
fig,axs=plt.subplots(1,2,figsize=(19,8.6))
for ax,(dw,P,title) in zip(axs,cases):
    # body-fixed parts, X 132-230
    for n in d['names']:
        if n in ('HeadCradle','LidarPuck') or n.startswith(('PrintBay','Cam','Sensor','Crown','Brake','Extended','DF','Fixed','Mate','Pdn')): continue
        Q=d['b_'+n].astype(float); Q=Q[(Q[:,0]>132)&(Q[:,0]<230)]
        if not len(Q): continue
        y=Q[:,1].copy()
        if n.startswith(STACK):
            s=np.sign(np.median(y)); t=np.clip((s*y-7)/(24.5-7),0,1) if n.startswith('RollHousing') else 1.; y=y+s*dw*t
        elif n=='EndFrame': y=y+dw*np.clip(y/25.,-1,1)
        c=COL['EndFrame'] if n=='EndFrame' else COL['Stack']
        ax.plot(y,Q[:,2],',',color=c,alpha=.5,zorder=1)
    k=(NOSE[:,0]>132)&(NOSE[:,0]<230); ax.plot(NOSE[k,1],NOSE[k,2],',',color='#a49a70',alpha=.35,zorder=1)
    # front legs over all configurations, X 176-230
    l=(xb[:-1]>=180)&(xb[1:]<=192)
    def shifted(G):
        G=G[:,:,l].any(2); n=dw//2; out=np.zeros_like(G); half=len(yb)//2   # cells with y<0 (FR) / y>=0 (FL)
        out[n+half:]|=G[half:len(G)-n] if n else G[half:]
        out[:half-n]|=G[n:half] if n else G[:half]
        return out
    O=shifted(d['OCC']); T=shifted(d['TUCK'])
    ext=[yb[0],yb[-1],zb[0],zb[-1]]
    ax.imshow(np.ma.masked_where(~O.T,O.T),origin='lower',extent=ext,cmap='Greys',vmin=0,vmax=2.2,alpha=.55,zorder=3,interpolation='nearest')
    ax.contour((yb[:-1]+yb[1:])/2,(zb[:-1]+zb[1:])/2,T.T.astype(float),[.5],colors='#e07020',linewidths=1.0,zorder=3)
    ax.contour((yb[:-1]+yb[1:])/2,(zb[:-1]+zb[1:])/2,O.T.astype(float),[.5],colors='#606060',linewidths=.8,zorder=3)
    # corridor
    ax.add_patch(Rectangle((-80,49.25),160,80.9-49.25,fill=False,ec='#1f7a3a',lw=2,ls='-',zorder=5))
    ax.text(0,65,'body-fixed corridor\n160 x 31.7 mm (end frame top Z49.3 to nose floor Z80.9)',ha='center',fontsize=8.5,color='#1f7a3a',zorder=6)
    ax.add_patch(Rectangle((-24.4-dw,-43.5),2*(24.4+dw),87,fill=False,hatch='//',ec='#6a5a9a',lw=.8,zorder=4))
    ax.text(0,-52,f'between barrels {48.8+2*dw:.0f} mm: housing ears + end-frame web',ha='center',fontsize=8,color='#4a3a7a')
    ax.axvline(0,color='k',ls=':',lw=.8)
    for s in (1,-1): ax.add_patch(Circle((s*(68+dw),0),43.5,fill=False,ls='--',lw=.8,ec='#555'))
    # folds at FL roll -62, 0, +62 (FR mirrored at the same magnitude)
    for phi,ls in ((-62,':'),(0,'-'),(62,'--')):
        for sd in (1,-1):
            F=fold(P,phi,dw,sd,n=40)
            for mem,c in (('fixed','#d4148c'),('bight','#7a0c55'),('moving','#ff4fb8')):
                X=F[mem]; ax.plot(X[:,1],X[:,2],ls=ls,color=c,lw=4.2 if phi==0 else 2.2,alpha=.95 if phi==0 else .8,zorder=7,solid_capstyle='round')
    if dw==0:
        for (y,z,t) in ((4.0,2.2,'moving lanes meet:\n0.78 mm gap (needs 2)'),(27.7,50.9,'bight in FL upper hip\nplug path: -3.0 mm')):
            ax.plot([y,-y] if y>1 else [y],[z,z] if y>1 else [z],'x',color='red',ms=13,mew=3,zorder=9)
            ax.annotate(t,(y,z),(y+28,z-28 if z<20 else z+22),fontsize=9,color='red',arrowprops=dict(arrowstyle='->',color='red'),zorder=9)
    else:
        ax.annotate('min gaps over 701 configurations:\nFR fold 8.8, hip plug 7.8, carrier 8.0,\nnose 10.9, tucked thigh 31.1, end frame 4.5 (support)\nplug-access boxes at standing >= 2.2',
                    (40,35),(-148,-88),fontsize=9,color='#5a0a3c',arrowprops=dict(arrowstyle='->',color='#5a0a3c'))
    ax.set_xlim(-150,150); ax.set_ylim(-95,125); ax.set_aspect('equal'); ax.grid(alpha=.25)
    ax.set_xlabel('Y mm (front view, +Y = left)'); ax.set_ylabel('Z mm (0 = roll-axis height)'); ax.set_title(title,fontsize=11)
fig.suptitle('Front roll crossing as an inboard rolling U-fold (front view, Y-Z).  Grey: front legs in the fixed-lane section X180-192, all 701 configurations (orange line: tucks).\n'
             'Blue/purple: roll stacks and end frame X132-230; tan: N2b nose.  Magenta: fold - fixed lane (X185, body), dark bight, light moving lane (X212, carrier); thick roll 0, dashed +62, dotted -62.',fontsize=10)
plt.tight_layout(rect=(0,0,1,.93)); plt.savefig('renders/front_inboard_space.png',dpi=100)
