"""Move the fixed FR riser cradle clear of the side-grip extraction lane."""
from dataclasses import replace
from functools import lru_cache

import cadquery as cq
import numpy as np

from geometry import V, box, cylinder
from n2b import DEST
from scallop_access import installed_segments, static
from route import Arc, endpoints, parallel_offset, station_samples


OFFSET=6.5


@lru_cache(None)
def fixed_runs(kin,revision='anchors'):
    result=[]
    for run in static(kin,revision):
        if run.name!='FRComb2ToRollFixed':
            result.append(run)
            continue
        s=run.sections
        v=np.array([-OFFSET,0.,0.])
        _,low=endpoints((s[1],))
        _,upper=endpoints((s[2],))
        _,end=endpoints((s[-1],))
        a=low.copy();a[2]=-35.
        b=a+v+np.array([0.,0.,26.])
        offset=parallel_offset(a,b,np.array([0.,0.,1.]))
        curves=[Arc(c.start+v,c.center+v,c.end+v,c.halfway+v,c.radius,c.angle) for c in s[3:6]]
        line=(curves[-1].end,end)
        result.append(replace(run,sections=(*s[:2],(low,a),*offset,(b,upper+v),*curves,line)))
    return tuple(result)


def route_cable(k):
    return next(s for s in fixed_runs(k) if s.name=='FRComb2ToRollFixed')


def solid_cable(run, radius):
    edges=[cq.Edge.makeThreePointArc(V(*s.start),V(*s.halfway),V(*s.end)) if isinstance(s,Arc)
           else cq.Edge.makeLine(V(*s[0]),V(*s[1])) for s in run.sections]
    path=cq.Wire.assembleEdges(edges)
    ring=cq.Wire.makeCircle(radius,edges[0].startPoint(),edges[0].tangentAt(0))
    return cq.Solid.sweep(ring,[],path,True,True)


def build():
    from extended import step
    from check import exact_bound
    k,_,_=installed_segments()
    lead=route_cable(k)
    step('RollCable',solid_cable(lead,lead.diameter/2),DEST)
    step('CableReserve',solid_cable(lead,lead.envelope_diameter/2+.55),DEST)
    transverse=lead.sections[-3]
    center=transverse.halfway
    # An open cradle on the body side of the upper riser. This preserves a
    # straight M3 installation axis and avoids a trapped printed groove.
    x,y,z=center
    blank=box(x-4.,y-2.,z-4.5,8.,13.,8.0)
    mount_y,mount_z=-66.2,41.1
    lug=box(x+1.,mount_y-3.3,mount_z-3.3,94.2-x-1.,6.6,6.6)
    mouth=solid_cable(lead,lead.envelope_diameter/2+.45)
    clip=blank.fuse(lug).cut(mouth).cut(box(x-3.7,y-2.1,z+1.,7.4,3.5,4.0)).cut(
        cylinder(x-4.1,mount_y,mount_z,1.65,12.,(1,0,0))).clean()
    main=max(clip.Solids(),key=lambda s:s.Volume())
    step('CableClip',main,DEST)
    print('FR clip',center.tolist(),'minimum bend',lead.radius,'length',lead.length,
          'clip bounds', exact_bound(main),flush=True)


if __name__=='__main__':build()
