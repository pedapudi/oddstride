"""Nearest points for named cable/hardware pairs at given poses (candidate model).
usage: witness.py POSE PAIRNAME [POSE PAIRNAME ...]   POSE = Stand0|Tuck-62|Tuck62|<index>
PAIRNAME 'Seg / Part' (part may be another segment)."""
import sys,os,json
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
import motion_check as mc
from datum import *
from segment_check import installed_segments, poses
from verify import Item, tube, frame_id, EYE
import fcl
kin,refs,raw=installed_segments()
w=route.world(kin,raw)
allp=dict(poses(kin,refs,True)) if any(a.isdigit() for a in sys.argv[1::2]) else {}
allp.update(dict(poses(kin,refs,False)))
for pose,pair in zip(sys.argv[1::2],sys.argv[2::2]):
    key=int(pose) if pose.isdigit() else pose
    q=allp[key];D=kin.deltas(q)
    segs={s.name:s for s in mc.static_segments(kin,'anchors')}
    flex={s.name:s for s in mc.flex_segments(kin,q,D,'anchors')}
    a,b=[x.strip() for x in pair.split('/')]
    def item(n):
        if n in segs:
            s=segs[n];o=frame_id(kin,s.leg,s.frame);it=Item(n,o,*tube(s.sections,s.envelope_diameter,guard=False));it.loc(D.get(o,EYE) if o else EYE);return it,s
        if n in flex:
            s=flex[n];it=Item(n,-1,*tube(s.sections,s.envelope_diameter));return it,s
        o,v,f=w[n];it=Item(n,o,v,f);it.loc(D.get(o,EYE) if o else EYE);return it,None
    A,sa=item(a);B,sb=item(b)
    r=fcl.DistanceResult();d=fcl.distance(A.obj,B.obj,fcl.DistanceRequest(enable_nearest_points=True,enable_signed_distance=True),r)
    print(pose,pair,'dist',round(d,3),'pA',np.round(r.nearest_points[0],1),'pB',np.round(r.nearest_points[1],1), 'q',{l:np.round(v,1).tolist() for l,v in q.items() if l==a[:2]})
