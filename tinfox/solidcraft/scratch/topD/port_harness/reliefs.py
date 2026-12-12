"""Side-milled, open clearances around the fixed front cables and header exits."""
from collections import defaultdict
from pathlib import Path
import math
import numpy as np
import fcl
from shapely.geometry import LineString
from shapely.ops import unary_union
from port_layout import *
from port_routes import harness,Arc,Helix
from fixed_design import export_one,fixed_design
from installed import installation
from working_sweep import shape
from study import paint,box,rounded
from harness_clearance import TESSELLATION

def samples(sections):
    result=[]
    for s in sections:
        if isinstance(s,(Arc,Helix)):
            length=s.length if isinstance(s,Helix) else s.radius*s.angle
            v=s.sample(max(3,math.ceil(length)))
        else:v=np.linspace(*s,max(2,math.ceil(np.linalg.norm(s[1]-s[0]))+1))
        result.extend(v if not result else v[1:])
    return np.array(result)

def route_sections(run):
    pr=[]
    for c in run.commands:
        p=c['params']
        if c['command']=='sketch.line3d':pr.append(np.array(p['points']))
        if c['command']=='sketch.arc3d':
            a,b,g=map(np.asarray,(p['start'],p['through'],p['end']))
            n=np.cross(b-a,g-a);n/=np.linalg.norm(n)
            center=a+np.linalg.solve(np.vstack((b-a,g-a,n)),[(b-a)@(b-a)/2,(g-a)@(g-a)/2,0.])
            angle=2*math.acos(np.clip((a-center)@(b-center)/(np.linalg.norm(a-center)**2),-1,1))
            pr.append(Arc(a,center,g,b,np.linalg.norm(a-center),angle))
    return pr

def cut_windows(only=None,custom_spec=None,stem_prefix="",pan_reference=None,radial_clearance=2.75,
                references=None):
    if custom_spec is None:
        k,_,_=installation();terms,_,_=harness(k)
        from bundles import pack_tails
        spec=[(t.name,t.leg,t.diameter,samples(t.sections)) for t in pack_tails(terms) if t.frame=="rollfixed"]
        spec +=[(n,r.leg,r.diameter,samples(route_sections(r))) for n,r in fixed_design()[0].items() if r.leg[0]=='F']
    else:
        spec=custom_spec
    baseline={"PortPan":("ExtendedPan",HERE/"ClosePanLeadPass.sc"),"PortCrown":("CrownWithTail",DIR/"PortCrown.sc")}
    if pan_reference is not None:
        baseline["PortPan"]=pan_reference
    for leg,n in zip(("FL","FR"),("ExtendedPan (2) (2)","ExtendedPan (4)")):
        baseline[leg+"BottomGland"]=("ExtendedPan",HERE/("CloseSeal"+leg+"Bottom.sc"))
    baseline["PortBay"]=("PrintBay",HERE/"CloseBayChannel.sc")
    if custom_spec is not None:
        for leg in ("RL","RR"):
            baseline[leg+"TopGland"]=("ExtendedPan",DIR/(leg+"TopGland.sc"))
    baseline.update(references or {})
    load=__import__('aft_clearance').sources()[0]['read_stl']
    for stem,(n,source) in baseline.items():
        if only and stem not in only:continue
        stock=stem+"WindowStock"
        if (stem=="PortPan" and pan_reference is not None) or stem in (references or {}):
            stock=stem_prefix+stock
        if not (DIR/(stock+".stl")).exists():export_one(stock,source)
        v,f=load(DIR/(stock+".stl"));ob=shape(v,f);lo,hi=v.min(0),v.max(0);commands=[]
        toolnames=[]
        setups=[(sy,False) for sy in (-1,1)]
        if custom_spec is not None and stem=="PortPan":
            setups += [(sy,True) for sy in (-1,1)]
        for sy,underside in setups:
            shapes=[]; lands=[]
            for name,leg,dia,p in spec:
                if LEGS[leg][1]!=sy:continue
                if custom_spec is not None and stem=="PortPan" and (leg[0]=="F")!=underside:continue
                probe=fcl.CollisionObject(fcl.Sphere(.01))
                rad=dia/2+radial_clearance
                a,b=p.min(0),p.max(0)
                if np.any(a>hi+rad) or np.any(b<lo-rad):continue
                close=np.zeros(len(p),dtype=bool)
                for i,pt in enumerate(p):
                    if (np.any(pt>hi+rad+1) or np.any(pt<lo-rad-1)):continue
                    probe.setTranslation(pt)
                    close[i]=fcl.distance(probe,ob,fcl.DistanceRequest(),fcl.DistanceResult())<=rad+1
                # Each 1 mm chord is included whenever either end falls
                # in the stock's machining allowance.
                for i in np.flatnonzero(close[:-1]|close[1:]):
                    vertical=underside or stem in ("PortCrown","PortBay")
                    seg=p[i:i+2][:,[0,1] if vertical else [0,2]]
                    shapes.append(LineString(seg).buffer(rad,quad_segs=10))
                    if underside:
                        lands.append(max(p[i,2],p[i+1,2])+rad+.3)
                    else:
                        lands.append((min(p[i,2],p[i+1,2]) if vertical else min(sy*p[i,1],sy*p[i+1,1]))-rad-.3)
            depths=defaultdict(list)
            for j,y in enumerate(lands):
                depths[math.floor(y/5.) if stem=="PortPan" else 0].append(j)
            for ids in depths.values():
                union=unary_union([shapes[i] for i in ids])
                polys=list(union.geoms) if union.geom_type=="MultiPolygon" else [union]
                for i,poly in enumerate(polys):
                    if poly.is_empty:continue
                    # Rotate local XY into world XZ. Each end mill has a
                    # single unobstructed +/-Y setup through this side wall.
                    local=[lands[j] for j in ids if poly.intersects(shapes[j])]
                    reach=max(local) if underside else min(local)
                    pts=np.array(poly.buffer(.10).simplify(.07).exterior.coords[:-1]);
                    if not vertical:pts[:,1]*=-sy
                    tag=stem_prefix+("Left" if sy>0 else "Right")+str(len(toolnames))
                    origin=[0.,0.,-78.] if underside else [0.,0.,reach] if vertical else [0.,sy*reach,0.]
                    depth=reach+78. if underside else 142.-reach
                    commands += [cmd("sketch.create",name="OuterAccess"+tag,plane=dict(
                        origin=origin,x_dir=[1.,0.,0.],y_dir=[0.,1.,0.] if vertical else [0.,0.,-float(sy)])),
                        cmd("sketch.line",points=pts.tolist(),closed=True),cmd("sketch.finish"),
                        cmd("solid.extrude",distance=depth,operation="new",body_name="WireWindow"+tag)]
                    toolnames.append("WireWindow"+tag)
        dest=stem_prefix+stem+"Clear"
        if commands:
            commands.append(cmd("solid.combine",target=n,tools=toolnames,operation="cut"))
            make(dest,commands,source)
            make(dest+"Sections",[cmd("inspect.measure")],DIR/(dest+".sc"),keep=False,results=True)
            bodies=json.loads((DIR/(dest+"Sections_out.json")).read_text())[0]["bodies"]
            if len(bodies)>1 and stem=="PortPan":
                # The side slots release thin wall chips. The central bosses
                # remain on the pan, inside the lateral depth stops.
                retained=[b for b in bodies if b["bbox"]["min"][0]<-170 and b["bbox"]["max"][0]>130]
                assert len(retained)==1
                scraps=[b["name"] for b in bodies if b not in retained]
                assert max(b["volume_mm3"] for b in bodies if b not in retained)<500.
                commands.append(cmd("solid.remove",bodies=scraps))
                commands.append(cmd("body.rename",body=retained[0]["name"],name=stem_prefix+"MachinedPan"))
                make(dest,commands,source)
            if len(bodies)>1 and stem in ("FLBottomGland","FRBottomGland"):
                sy=LEGS[stem[:2]][1];lo,hi=sorted((sy*35.8,sy*40.2))
                last_land=max(b["bbox"]["min"][0] for b in bodies)
                # Stop once the splice engages the last gland finger.
                x_end=last_land+2.5 if stem.startswith("FR") else 91.15
                spine=stem_prefix+"InnerSpine"
                commands += rounded(spine,"XY",-49.1,[25.05,lo],[x_end,hi],2.,3.)
                commands.append(cmd("solid.combine",target=n,tools=[b["name"] for b in bodies if b["name"]!=n]+[spine],operation="join"))
                make(dest,commands,source)
            export_one(dest)
        elif (DIR/(dest+".sc")).exists():
            import time
            archive=DIR/"superseded"/str(time.time_ns());archive.mkdir(parents=True)
            for path in DIR.glob(dest+".*"):path.rename(archive/path.name)
        print(dest,len(commands),flush=True)

def power_link():
    link=fixed_design()[2];w=link.commands
    start=next(i for i,c in enumerate(w) if c["command"]=="sketch.line3d" and
        abs(c["params"]["points"][0][0]-1.)<.001)
    commands=w[:start]; p=np.array([25.,-77.,8.1]);q=np.array([49.,-75.7,8.1]);mid=(p+q)/2
    R=(24.**2+1.3**2)/(4*1.3)
    from port_routes import arc
    c1=p+[0,R,0];c2=q-[0,R,0]
    sections=[(np.array(w[start]["params"]["points"][0]),p),arc(p,mid,c1,np.array([0.,0.,1.])),
              arc(mid,q,c2,np.array([0.,0.,-1.])),(q,np.array([73.3,-75.7,8.1]))]
    for sec in sections:
        if isinstance(sec,Arc):commands.append(cmd("sketch.arc3d",start=sec.start.tolist(),through=sec.halfway.tolist(),end=sec.end.tolist()))
        else:commands.append(cmd("sketch.line3d",points=[u.tolist() for u in sec]))
    commands.append(cmd("sketch.arc3d",start=[73.3,-75.7,8.1],through=[91.3,-57.7,8.1],end=[73.3,-39.7,8.1]))
    count=len(commands)-1
    commands +=[cmd("sketch.finish"),cmd("solid.pipe",path_sketch="Path_PdnLinkFixed",path=[f"w{i+1}" for i in range(count)],diameter=9.,body_name="PdnLinkFixed")]
    make("PortLink",commands+paint("PdnLinkFixed","#a469a4","PLA"));export_one("PortLink")
    make("PortPowerLink",[ins(DIR/"PortLink.sc","ComputerPowerWire")]+[c for k,p in fixed_design()[3].items() for c in p.commands("LinkMate"+k)])
if __name__=="__main__":power_link();cut_windows()
