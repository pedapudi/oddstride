"""Swept clearance of thigh-fixed knee-plug envelopes (plug body + first wire bend)
for different knee port clockings, over standing, tucks and the 698-pose sweep.
Checks only; the envelopes are the supplier plug (12.70 incl. terminals) and an R11.7 bend."""
import sys,math,itertools
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments, poses
from port_routes import frontrear
from verify import Item, tube, frame_id, EYE
import trimesh, fcl
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
PL=list(poses(kin,refs,True))
def rot(axis,ang):
    a=unit(axis);K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+math.sin(ang)*K+(1-math.cos(ang))*K@K
def probes(leg,which,clock_deg,d):
    p,m=frontrear(leg+'Knee',which)
    c,ax,u,v,_=pitch(leg)[0]
    R=rot(ax,math.radians(clock_deg))
    mouth=c+R@(p.mouth-c);out=R@p.outward;tan=R@p.tangent;axl=R@p.axial
    box=np.array([mouth+t*out+x*tan+y*axl for t,x,y in itertools.product((0,12.7),(-6.65,6.65),(-2.25,2.25))])
    hull=trimesh.convex.convex_hull(box)
    dirv={'+t':tan,'-t':-tan,'+a':axl,'-a':-axl}[d]
    a0=mouth+12.7*out;a1=a0+1.0*out;cen=a1+11.7*dirv
    ts=np.linspace(0,math.pi/2,12)
    arc=[cen-11.7*dirv*math.cos(t)+11.7*out*math.sin(t) for t in ts]
    pts=np.array([a0,*arc,arc[-1]+8*dirv])
    tv,tf=tube([pts],5.67,guard=False)
    ang=math.degrees(math.atan2((mouth-c)@np.array([0,0,1.]),(mouth-c)@np.array([LEGS[leg][0]*1.,0,0])))
    return hull,(tv,tf),ang,mouth
for leg in sys.argv[1].split(','):
    thigh=frame_id(kin,leg,'thigh')
    parts=[Item(n,o,v,f) for n,(o,v,f) in w.items() if o!=thigh and not n.startswith(('Fixed','PdnLinkFixed','Mate'))]
    for spec in sys.argv[2:]:
        which,clock,d=spec.split(':');clock=float(clock)
        hull,(tv,tf),ang,mouth=probes(leg,which,clock,d)
        P=[Item('plug',thigh,hull.vertices,hull.faces.astype(np.int32)),Item('bend',thigh,tv,tf)]
        worst={}
        for lab,q in PL:
            D=kin.deltas(q)
            for it in P: it.loc(D[thigh])
            for o in parts:
                o.loc(D.get(o.o,EYE) if o.o else EYE)
                for it in P:
                    if np.any(it.a>o.b+6) or np.any(o.a>it.b+6): continue
                    dd=fcl.distance(it.obj,o.obj,fcl.DistanceRequest(),fcl.DistanceResult())
                    k=(it.n,o.n)
                    if k not in worst or dd<worst[k][0]: worst[k]=(dd,lab)
        bad=sorted([(v[0],k,v[1]) for k,v in worst.items() if v[0]<2.5])
        print(leg,spec,'port angle %.0f'%ang,'mouth',np.round(mouth,1),'->',[(round(a,2),'/'.join(k),l) for a,k,l in bad[:8]],flush=True)
