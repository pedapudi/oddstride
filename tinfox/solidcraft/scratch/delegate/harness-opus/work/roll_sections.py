"""yz sections around the FL roll axis at several x: body parts (black) and carrier/thigh at standing and both tucks."""
import sys
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments, poses, station_samples
from verify import EYE
import trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
P=dict(poses(kin,refs,False))
leg=sys.argv[1] if len(sys.argv)>1 else 'FL'
xs=[float(a) for a in sys.argv[2:]] or [125,140,150,160,170,178,186,196]
sx=1 if leg[0]=='F' else -1; sy=1 if leg[1]=='L' else -1
body=[n for n in w if w[n][0]==0 and not n.startswith(('Mate','Fixed','Pdn','Vendor'))]
mov={'Carrier':None,'ThighInner':None,'ThighOuter':None,'VendorMotor'+leg+'Hip':None,'VendorMotor'+leg+'Knee':None}
suffix={'FL':'','FR':' (2)','RL':' (3)','RR':' (4)'}[leg]
fig,axs=plt.subplots(2,(len(xs)+1)//2,figsize=(5.2*((len(xs)+1)//2),10))
for ax,x in zip(axs.ravel(),xs):
    X=sx*x
    for n in body:
        o,v,f=w[n]
        if v[:,0].min()>X or v[:,0].max()<X: continue
        s=trimesh.Trimesh(v,f,process=False).section(plane_origin=[X,0,0],plane_normal=[1,0,0])
        if s is None: continue
        for e in s.discrete: ax.plot(sy*e[:,1],e[:,2],'k',lw=.6)
        c=v.mean(0)
        if abs(c[1]-sy*68)<120 and any(abs(e[:,1].mean()-sy*68)<70 for e in s.discrete): ax.text(sy*s.discrete[0][0,1],s.discrete[0][0,2],n[:10],fontsize=5)
    for lab,col in (('Stand0','C0'),('Tuck-62','C1'),('Tuck62','C2')):
        D=kin.deltas(P[lab])
        for n0 in mov:
            n=n0+(suffix if not n0.startswith('Vendor') else '')
            if n not in w: continue
            o,v,f=w[n];T=D.get(o,EYE);vv=v@T[:3,:3].T+T[:3,3]
            if vv[:,0].min()>X or vv[:,0].max()<X: continue
            s=trimesh.Trimesh(vv,f,process=False).section(plane_origin=[X,0,0],plane_normal=[1,0,0])
            if s is None: continue
            for e in s.discrete: ax.plot(sy*e[:,1],e[:,2],color=col,lw=.6)
    for r in (43.5,49.1,56):
        t=np.linspace(0,np.pi,100);ax.plot(68+r*np.cos(t),r*np.sin(t),':',color='gray',lw=.5)
    ax.set_title(f'{leg} x={X}');ax.set_aspect('equal');ax.set_xlim(-10,150);ax.set_ylim(-20,110)
fig.text(.01,.01,'black body, C0 standing, C1 Tuck-62, C2 Tuck62; y shown outboard-positive')
fig.savefig(f'scratch/delegate/harness-opus/work/roll_{leg}.png',dpi=70)
