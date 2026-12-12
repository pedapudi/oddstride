import sys
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments
import trimesh, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
fig,axs=plt.subplots(1,3,figsize=(18,6))
for n in ('SensorFascia','SensorBezel','HeadCradle','ThighInner','VendorMotorFLKnee','EndFrame','Carrier'):
    o,v,f=w[n]; m=trimesh.Trimesh(v,f,process=False)
    for ax,(orig,nrm,ix,iy) in zip(axs,(([0,0,0],[0,0,1],0,1),([0,85,0],[0,1,0],0,2),([0,60,0],[0,1,0],0,2))):
        s=m.section(plane_origin=orig,plane_normal=nrm)
        if s is None: continue
        for e in s.discrete: ax.plot(e[:,ix],e[:,iy],lw=.8,label=n)
for ax,t in zip(axs,('z=0 (x,y)','y=85 (x,z)','y=60 (x,z)')):
    ax.set_title(t);ax.set_aspect('equal');ax.set_xlim(150,300)
    if t.startswith('y'):
        for r in (44,48.84,57): 
            tt=np.linspace(0,2*np.pi,200);ax.plot(221.9+r*np.cos(tt),r*np.sin(tt),':',lw=.5,color='gray')
        ax.set_ylim(-70,70)
    else: ax.set_ylim(0,180)
h,l=axs[0].get_legend_handles_labels();d=dict(zip(l,h));fig.legend(d.values(),d.keys(),loc='lower center',ncol=7)
fig.savefig('scratch/delegate/harness-opus/work/fascia.png',dpi=70)
