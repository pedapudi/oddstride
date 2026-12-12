"""Repeat the handed-off, clamped 698-pose sweep with every installed solid."""
import sys
import json
import itertools
import math
from collections import defaultdict
import numpy as np
import fcl
from installed import *
from port_routes import harness,crossing_factory
from harness_clearance import POSES
from terminal_paths import Helix
from harness_crossings import Arc
from working_sweep import K
from terminal_verify import frame_id
from bundles import pack_tails,pack_bows

EYE=np.eye(4); MASK=6.; CHORD=.045
SIGNS=np.array(list(itertools.product((-1,1),repeat=3)))

def tube(path,diam,guard=True):
    pieces=[]
    for s in path:
        if hasattr(s,"radius_2d"):
            pieces.append(s.sample(max(2,math.ceil(s.length/math.sqrt(8*s.radius*.025)))))
        elif isinstance(s,(Arc,Helix)):
            a=s.angle if isinstance(s,Arc) else abs(s.angle)
            r=s.radius if isinstance(s,Arc) else s.radius_at_axis
            pieces.append(s.sample(max(2,math.ceil(a/(2*math.acos(1-.025/r))))))
        else:pieces.append(np.array(s))
    p=np.concatenate((pieces[0],*(u[1:] for u in pieces[1:])))
    seg=np.diff(p,axis=0);d=seg/np.linalg.norm(seg,axis=1)[:,None]
    t=np.vstack((d[0],d[:-1]+d[1:],d[-1]));t/=np.linalg.norm(t,axis=1)[:,None]
    # Transport the section along the pipe; its circumscribed polygon
    # covers both the inter-section chord error and the curved surface.
    u=np.empty_like(t);u[0]=np.cross(t[0],np.eye(3)[np.argmin(abs(t[0]))]);u[0]/=np.linalg.norm(u[0])
    for i in range(1,len(t)):
        u[i]=u[i-1]-t[i]*(t[i]@u[i-1]);u[i]/=np.linalg.norm(u[i])
    v=np.cross(t,u)
    n=16 if guard else 24
    r=(diam/2+.045)/math.cos(math.pi/n) if guard else diam/2
    phi=np.arange(n)*math.tau/n
    rings=p[:,None,:]+r*(np.cos(phi)[None,:,None]*u[:,None,:]+np.sin(phi)[None,:,None]*v[:,None,:])
    pts=np.vstack((rings.reshape(-1,3),p[0],p[-1]))
    i,j=np.meshgrid(np.arange(len(p)-1),np.arange(n),indexing="ij")
    a=(i*n+j).ravel();b=(i*n+(j+1)%n).ravel();c=a+n;e=b+n
    j=np.arange(n);k=(j+1)%n;last=(len(p)-1)*n
    faces=np.vstack((np.column_stack((a,b,c)),np.column_stack((b,e,c)),
       np.column_stack((j*0+len(pts)-2,k,j)),np.column_stack((j*0+len(pts)-1,last+j,last+k)))).astype(np.int32)
    return pts,faces

class Item:
    def __init__(self,n,o,v,f):
        self.n=n;self.o=o;self.v=v;self.f=f;self.obj=shape(v,f)
        a,b=v.min(0),v.max(0);self.c=(a+b)/2;self.h=(b-a)/2
        self.loc(EYE)
    def loc(self,t):
        self.t=t;self.obj.setTransform(fcl.Transform(t[:3,:3],t[:3,3]))
        c=t[:3,:3]@self.c+t[:3,3];h=abs(t[:3,:3])@self.h
        self.a=c-h;self.b=c+h

def check(full,label):
    kin,pp,world=installation()
    ports,lengths,issues=harness(kin)
    surfaces={n:Item(n,*item) for n,item in world.items()}
    fixed=[n for n in surfaces if n.startswith(("Fixed","PdnLinkFixed"))]
    base=[a for a in surfaces.values() if a.n not in fixed]
    term=[(t,Item(t.name,frame_id(kin,t.leg,t.frame),*tube(t.sections,t.diameter))) for t in pack_tails(ports)]
    poses=[]
    if full:
        data=json.loads(POSES.read_text())["poses"];assert len(data)==698
        poses += [(i,{l:kin.clamp(l,kin.sc_values(l,v))[0] for l,v in p["joints_deg"].items()}) for i,p in enumerate(data)]
    for s,r in (("Stand",0),("Tuck",-62),("Tuck",62)):
        poses.append((s+str(r),{l:kin.sc_values(l,(r,pp[s][l+"_hip"],pp[s][l+"_knee"])) for l in kin.legs}))
    nearest={};violations=defaultdict(dict);counts=defaultdict(lambda:[0,0]);cache={};rad={}
    wire_gaps={};wire_hits=defaultdict(dict);wire_counts=defaultdict(lambda:[0,0])
    rear_crossovers={}
    for leg in ("RL","RR"):
        ob=surfaces["Fixed"+leg+"Hip"]
        cable=next(ob for t,ob in term if t.name=="Race"+leg+"KneePair")
        g=fcl.distance(ob.obj,cable.obj,fcl.DistanceRequest(),fcl.DistanceResult())
        rear_crossovers[leg]=max(0.,g-2*CHORD)
    def cable_id(n):
        if n=="PdnLinkFixed":return n
        leg=next(l for l in LEGS if l in n)
        if "LogicTo" in n:return leg+"feed"
        if "CAN" in n:
            return leg+("distal" if "Pitch" in n or "Knee" in n else "proximal")
        return leg+("Knee" if "Knee" in n or "UnderCup" in n else "Hip" if "Hip" in n else "Roll")
    for index,q in poses:
        key="sweep" if isinstance(index,int) else index;t=kin.deltas(q)
        for a in base:
            if a.o:a.loc(t[a.o])
        aa=np.stack([a.a for a in base]);bb=np.stack([a.b for a in base])
        def rows():
            for n in fixed:
                yield surfaces[n], {"Boot"+n[5:]} if n.startswith("Fixed") else {"LinkMateCore","LinkMatePower"}
            for spec,ob in term:
                if ob.o:ob.loc(t[ob.o])
                omit={spec.joined_mate}
                if ob.n.startswith("LogicToRoll"):
                    n=list(LEGS).index(spec.leg)+1;omit.add(f"DFLogicJ_CAN_BUS_{n}")
                yield ob,omit
            for s in pack_bows(list(crossing_factory(kin,q,t))):
                rr=min(x.radius for x in s.arcs);rad[s.name]=min(rr,rad.get(s.name,math.inf))
                yield Item(s.name,-1,*tube(s.arcs,s.diameter)),set()
        wires=list(rows())
        for c,omit in wires:
            gaps=np.maximum(0,np.maximum(c.a-bb,aa-c.b))
            for j in np.flatnonzero(np.einsum('ij,ij->i',gaps,gaps)<MASK**2):
                ob=base[j]
                if ob.n in omit:continue
                same=c.o==ob.o and c.o>=0
                cachekey=(c.n,ob.n)
                if same and cachekey in cache:g=cache[cachekey]
                else:
                    g=fcl.distance(c.obj,ob.obj,fcl.DistanceRequest(),fcl.DistanceResult())
                    if g>0 and np.all(c.a>=ob.a) and np.all(c.b<=ob.b):
                        point=(c.t[:3,:3]@c.v[0]+c.t[:3,3]-ob.t[:3,3])@ob.t[:3,:3]
                        if K.contains(ob.v,ob.f,point):g=-1
                    if same:cache[cachekey]=g
                gap=max(0.,g-CHORD-(CHORD if c.n in fixed else 0.))
                if gap>=MASK:continue
                if key not in nearest or gap<nearest[key][0]: nearest[key]=[gap,c.n,ob.n,index]
                if gap<2:
                    counts[key][0]+=int(g<=0.);counts[key][1]+=1
                    name=c.n+" / "+ob.n
                    before=violations[key].get(name)
                    if before is None or gap<before[0]:violations[key][name]=[gap,index,bool(g<=0.)]
        if "pairs" in sys.argv:
            wa=np.array([v.a for v,_ in wires]);wb=np.array([v.b for v,_ in wires])
            for i,(c,_) in enumerate(wires):
                gapbox=np.maximum(0.,np.maximum(c.a-wb[i+1:],wa[i+1:]-c.b))
                for offset in np.flatnonzero(np.sum(gapbox**2,axis=1)<MASK**2):
                    other=wires[i+offset+1][0]
                    if cable_id(c.n)==cable_id(other.n):continue
                    pair=(c.n,other.n)
                    same=c.o==other.o and c.o>=0
                    if same and pair in cache:g=cache[pair]
                    else:
                        g=fcl.distance(c.obj,other.obj,fcl.DistanceRequest(),fcl.DistanceResult())
                        if same:cache[pair]=g
                    gap=max(0.,g-2*CHORD)
                    if key not in wire_gaps or wire_gaps[key][0]>gap:wire_gaps[key]=[gap,*pair,index]
                    if gap<2.:
                        wire_counts[key][0]+=int(g<=0.);wire_counts[key][1]+=1
                        name=" / ".join(pair);old=wire_hits[key].get(name)
                        if old is None or gap<old[0]:wire_hits[key][name]=[gap,index,bool(g<=0.)]
        if isinstance(index,int) and index%100==99:print(index+1,flush=True)
    out=dict(poses=len(poses),nearest=nearest,counts=counts,violations=violations,lengths=lengths,
             unresolved=issues,flexR=rad,solid_count=len(base),wire_nearest=wire_gaps,
             wire_counts=wire_counts,wire_violations=wire_hits,
             rear_fixed_hip_to_knee_race_mm=rear_crossovers)
    (DIR/(label+".json")).write_text(json.dumps(out,indent=1))
    print('minimum',nearest,'counts',dict(counts),'issues',issues,flush=True)
    print('run-to-run',wire_gaps,dict(wire_counts),flush=True)
    for pair,v in violations.get("Stand0",{}).items():print(pair,v)
if __name__=="__main__":check("full" in sys.argv,sys.argv[1])
