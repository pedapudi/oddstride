import sys, cadquery as cq, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import numpy as np
paths=sys.argv[2:]; xs=[float(v) for v in sys.argv[1].split(',')]
fig,ax=plt.subplots(1,len(xs),figsize=(7*len(xs),6))
ax=np.atleast_1d(ax)
shapes=[cq.importers.importStep(p).val() for p in paths]
for a,x in zip(ax,xs):
    for s,p in zip(shapes,paths):
        sec=s.intersect(cq.Solid.makeBox(1000,1000,1,cq.Vector(-500,-500,-0.5)).rotate((0,0,0),(0,1,0),90).translate((x,0,0)))
        for e in sec.Edges():
            pts=np.array([v.toTuple() for v in e.positions(np.linspace(0,1,12))])
            a.plot(pts[:,1],pts[:,2],lw=.8)
    for sy in (1,-1):
        a.add_patch(plt.Circle((sy*68,0),44,fill=False,ec='k',ls='--'))
    a.set_aspect('equal'); a.grid(alpha=.3); a.set_title(f'X={x}')
plt.savefig(sys.argv[0].replace('.py','.png'),dpi=60)
