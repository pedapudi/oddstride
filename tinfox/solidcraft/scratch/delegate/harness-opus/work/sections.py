"""Sections of FL hardware normal to the pitch axis (body y), standing pose, for routing study."""
import sys,os
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments, station_samples
import trimesh, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
kin,refs,raw=installed_segments()
w=route.world(kin,raw)
q={leg:(0.,30.,-60.) for leg in LEGS}
T=kin.deltas(q)
segs=route.static(kin,'anchors')+tuple(route.flex(kin,q,T,'anchors'))
names=[n for n in w if any(n.startswith(p) for p in ('ThighInner','ThighOuter','Carrier','VendorMotorFLHip','VendorMotorFLKnee','RollRetainer','RollHousing','OuterGuard','Guard','Pitch','KneeStator','InputCrank','Pushrod'))]
names=[n for n in names if not n.endswith(('(2)','(3)','(4)'))]
print(names)
ys=[float(a) for a in sys.argv[1:]] or [70,74,78,82,86,90,94,100]
fig,axs=plt.subplots(2,(len(ys)+1)//2,figsize=(5*((len(ys)+1)//2),10))
cols={}
for ax,y in zip(axs.ravel(),ys):
    for i,n in enumerate(names):
        o,v,f=w[n]
        if v[:,1].min()>y or v[:,1].max()<y: continue
        m=trimesh.Trimesh(v,f,process=False)
        s=m.section(plane_origin=[0,y,0],plane_normal=[0,1,0])
        if s is None: continue
        c=cols.setdefault(n,f'C{len(cols)%10}')
        for e in s.discrete:
            ax.plot(e[:,0],e[:,2],color=c,lw=.8,label=n)
    for sgm in segs:
        if sgm.leg!='FL':continue
        p=station_samples(sgm.sections)
        near=np.abs(p[:,1]-y)<3
        if near.any(): ax.plot(p[near,0],p[near,2],'k.',ms=2)
    for r in (39.25,44,48.95):
        t=np.linspace(0,2*np.pi,200);ax.plot(221.9+r*np.cos(t),r*np.sin(t),':',color='gray',lw=.5)
    ax.axvline(172.95,color='r',lw=.5)
    ax.set_title(f'y={y}');ax.set_aspect('equal');ax.set_xlim(150,290);ax.set_ylim(-70,70)
h,l=axs.ravel()[0].get_legend_handles_labels();d=dict(zip(l,h))
fig.legend(d.values(),d.keys(),loc='lower center',ncol=6,fontsize=7)
fig.savefig('scratch/delegate/harness-opus/work/sections_FL.png',dpi=70)
