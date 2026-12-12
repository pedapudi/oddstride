"""Developed map (alpha deg, s) of carrier-fixed runs near the hip fanout, coloured by radius."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from port_layout import bounds, MATE_WIDTH, MATE_THICKNESS, STROKE
kin,refs,raw=installed_segments()
leg=sys.argv[1]
fig,ax=plt.subplots(figsize=(11,7))
for s in route.static(kin):
    if s.leg!=leg or s.frame not in ('carrier',): continue
    p=station_samples(s.sections); P=np.array([polar(leg,x) for x in p])
    sc=ax.scatter(np.degrees(P[:,0]),P[:,1],c=P[:,2],s=4+s.envelope_diameter**2,cmap='viridis',vmin=44,vmax=62)
    ax.annotate(s.name.replace(leg,''),(np.degrees(P[len(P)//2,0]),P[len(P)//2,1]),fontsize=6)
for s in route.static(kin):
    if s.leg==leg and s.start=='RollMoving':
        p=station_samples(s.sections);P=np.array([polar(leg,x) for x in p]);ax.plot(np.degrees(P[:,0]),P[:,1],'r-')
from port_routes import frontrear
for w in ('upper','lower'):
    pp,m=stock_port(leg+'Hip',w)
    b=bounds(pp,0,motion_check_depth if False else 14.2+STROKE,MATE_WIDTH,MATE_THICKNESS)
    P=np.array([polar(leg,x) for x in b]); ax.plot(np.degrees(P[:,0]),P[:,1],'k.'); ax.annotate(m+' r%.0f-%.0f'%(P[:,2].min(),P[:,2].max()),(np.degrees(P[0,0]),P[0,1]),fontsize=7)
plt.colorbar(sc,label='r');ax.set_xlabel('alpha deg');ax.set_ylabel('s');ax.grid(True)
ax.axhspan(63.3-2.9-2,90+2.9,color='orange',alpha=.15)
ax.set_xlim(-100,130)
plt.savefig(f'scratch/delegate/harness-opus2/work/zone_{leg}.png',dpi=110)
