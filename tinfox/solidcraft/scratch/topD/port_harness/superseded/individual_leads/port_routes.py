"""Lines, tangent circular returns and circumferential leads from the plug backs."""
import math
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from scipy.optimize import brentq
from port_layout import *
from close_fixed import runs
from close_routes import routed_crossings
from dfma_service import BOARDS
from harness_crossings import Arc, Crossing, pitch_clock_axis
from terminal_paths import (Tail as StandardTail, Helix, fixed_port_tail, front_bow, rear_roll_release,
                            unit, POWER_OD, CAN_OD)
from working_harness import linework, PALETTE
from study import paint

class Tail(StandardTail):
    @property
    def length(self):
        return sum(s.radius*s.angle if isinstance(s,Arc) else s.length if hasattr(s,"sample")
                   else np.linalg.norm(s[1]-s[0]) for s in self.sections)
    @property
    def radius(self):
        return min((s.radius for s in self.sections if hasattr(s,"radius")),default=math.inf)

# Native tube and measurement share the same centreline elements.
def arc(a,b,c,normal):
    u=unit(a-c); v=unit(np.cross(normal,u))
    turn=math.atan2((b-c)@v,(b-c)@u)%math.tau
    r=np.linalg.norm(a-c)
    return Arc(a,c,b,c+r*(math.cos(turn/2)*u+math.sin(turn/2)*v),r,turn)

def poly(points,diam):
    points=[np.array(p,dtype=float) for p in points]
    v=[unit(b-a) for a,b in zip(points,points[1:])]
    r=5*diam; start=points[0]; out=[]
    for i,p in enumerate(points[1:-1]):
        a,b=v[i:i+2];theta=math.acos(np.clip(a@b,-1.,1.))
        if theta<1e-5:continue
        run=r*math.tan(theta/2)
        p0=p-run*a;p1=p+run*b
        if (p0-start)@a<-.001:raise ValueError(("insufficient bend land",p.tolist(),(p0-start)@a))
        if np.linalg.norm(p0-start)>1e-5:out.append((start,p0))
        n=unit(np.cross(a,b));c=p0+r*np.cross(n,a)
        out.append(arc(p0,p1,c,n));start=p1
    if (points[-1]-start)@v[-1]<-.001:raise ValueError(("end before bend",points[-1],start))
    if np.linalg.norm(start-points[-1])>1e-5:out.append((start,points[-1]))
    return tuple(out)

def end(p,key):
    offset=p.powers[0] if key=="Positive" else p.powers[1] if key=="Return" else -4.85
    return p.mouth+MATE_DEPTH*p.outward+offset*p.tangent

def frontrear(leg,which="lower"):
    pp=layout()[leg][3]
    ix=min(range(2),key=lambda i:pp[i].outward[2])
    if which=="upper":ix=1-ix
    return pp[ix],"Mate"+leg+str(ix+1)

def hip_wrap(leg):
    # A common external tangent connects the plug's R13 turn to the
    # motor guard circle. The latter includes the R44 flange and working
    # clearance and stays behind the front face of the optical fascia.
    p,m=frontrear(leg+"Hip","upper");a=end(p,"CAN")
    if leg.startswith("R"):return rear_hip_feed(leg,p,m)
    root=pitch_clock_axis(leg)[0].copy();root[1]=a[1]
    n=np.array([0.,float(LEGS[leg][0]),0.])
    r=5*CAN_OD;g=48.8 if leg[0]=="F" else 48.5;c=a+r*np.cross(n,p.outward)
    d=c-root;e=unit(d);k=(g-r)/np.linalg.norm(d)
    normal=k*e+math.sqrt(1-k*k)*np.cross(n,e)
    u=c+r*normal;v=root+g*normal
    phase=math.radians(57.5 if leg[0]=="F" else 142.526)
    w=root+g*np.array([math.cos(phase),0.,-math.sin(phase)])
    # The front pitch feed now starts at the upper knee quadrant. Where the
    # outlet falls behind the first arc, follow the guide on its other side.
    sections=(arc(v,w,root,n),)
    if leg[0]=="F":
        from cylinder_bow import crossing,FeedArc
        b=crossing(leg,2,30,np.eye(4),knee_side_exit(leg,2)).arcs[0].start
        alpha=math.radians(100.)
        departure=root+g*np.array([math.cos(alpha),0.,-math.sin(alpha)])
        # Double back beneath the motor, after passing the optical cradle
        # at the outboard station. The second elbow feeds the flex axially.
        rr=13.57;sy=LEGS[leg][1];yb=sy*b[1]
        U=(sy*root[1]-yb+rr)/2
        fold=FeedArc(leg,g,np.array([g*alpha,sy*root[1]-U]),np.array([0.,U]),-math.pi)
        sb=g*math.atan2(-b[2],b[0]-root[0]);last=FeedArc(leg,g,np.array([sb+rr,yb]),np.array([0.,-rr]),-math.pi/2)
        floor=root.copy();floor[1]=sy*(yb-rr)
        sections=(arc(v,departure,root,n),fold,arc(fold.sample(1)[1],last.sample(1)[0],floor,-n),last)
    return Tail("HipCANtoPitch"+leg,leg,"carrier",CAN_OD,(arc(a,u,c,n),(u,v),*sections),m),g,abs(a[1])

def rear_hip_feed(leg,p,m):
    from cylinder_bow import FeedArc
    # Turn out of the side of the plug below the translating pack.
    # A fixed guard circle bounds height at the pack plane throughout.
    sy=LEGS[leg][1];axis=np.array([0.,sy,0.])
    root=pitch_clock_axis(leg)[0];r=47.65;rb=13.5
    a=p.mouth+11.8*p.outward-4.85*p.tangent+2.1*axis
    v=a-root;v[1]=0.;radial=unit(v);rise=r-np.linalg.norm(v)
    width=math.sqrt(4*rb*rise-rise**2);b=a+width*axis+rise*radial
    mid=(a+b)/2;normal=unit(np.cross(axis,radial))
    sections=[arc(a,mid,a+rb*radial,normal),arc(mid,b,b-rb*radial,-normal)]
    s=r*math.atan2(-radial[2],radial[0]);y=b[1]*sy
    rr=14.;turn=FeedArc(leg,r,np.array([s-rr,y]),np.array([rr,0.]),math.pi/2)
    sections.append(turn)
    # Two equal tangent circles in the developed cylindrical surface
    # move the jacket back to the fixed rear pitch guide.
    start=np.array([-(s-rr),y+rr]);finish=np.array([r*math.radians(360.-142.526),30.6])
    ds,dy=finish-start;radius=(ds*ds+dy*dy)/(4*abs(dy))
    offset=np.array([0.,math.copysign(radius,dy)]);angle=2*math.atan2(dy,ds)
    flip=np.array([-1.,1.]);mid=(start+finish)/2
    sections.extend([FeedArc(leg,r,(start+offset)*flip,-offset*flip,-angle),
                     FeedArc(leg,r,(finish-offset)*flip,(mid-finish+offset)*flip,angle)])
    return Tail("HipCANtoPitch"+leg,leg,"carrier",CAN_OD,tuple(sections),m),r,30.6

def knee_side_exit(leg,lane):
    # The specified XT30(2+2)-F has a keyed right-angle takeoff. An
    # inboard exit and two equal tangent arcs carry the jacket across
    # the inner edge of the thigh. Both ends have axial tangents.
    p,m=frontrear(leg+"Knee")
    wire=("Positive","Return","CAN")[lane];dia=(POWER_OD,POWER_OD,CAN_OD)[lane]
    sy=LEGS[leg][1];inward=np.array([0.,-sy,0.]);origin=pitch_clock_axis(leg)[0]
    off=p.powers[lane] if lane<2 else -4.85
    a=p.mouth+11.8*p.outward+off*p.tangent+2.10*inward
    # Keep independent wire lanes aligned with their actual contacts.
    g=a.copy();g[1]=0.;base=origin.copy();base[1]=0.
    radial=unit(g-base);r=48.8;h=r-np.linalg.norm(g-base)
    span=math.sqrt(4*h*(5*dia+.4)-h*h)
    radius=(span**2+h*h)/(4*h)
    normal=unit(np.cross(inward,radial))
    c1=a+radius*radial; b=a+span*inward+h*radial
    mid=(a+b)/2;c2=b-radius*radial
    path=Tail("Port"+leg+"Knee"+wire,leg,"thigh",dia,
              (arc(a,mid,c1,normal),arc(mid,b,c2,-normal)),m)
    assert path.radius>=5*dia
    return path,b,radial

def pitch(leg,lane,angle):
    rear=leg[0]=="R"; origin,axis,x,z=pitch_clock_axis(leg); p,_=frontrear(leg+"Knee")
    diam=CAN_OD if lane==2 else POWER_OD
    # At stand the moving clip faces the lower knee connector, radially
    # beyond the required tangent circle. Its motor-axis span provides
    # room for the terminal's radial-to-axial bend.
    outer=(p.mouth-origin)@p.outward+MATE_DEPTH+5*diam+.5
    r=51.; station=23.5+3.2*lane
    if lane==2: _,r,station=hip_wrap(leg)
    span=101.5+3.2*lane-station
    neutral=82.526 if rear else -2.5
    extent=66.474 if rear else 82.5
    theta=math.radians(angle-neutral); phase=math.radians(90.+neutral-30.)
    def radial(t):return x*math.cos(t)+z*math.sin(t)
    if not rear:
        _,end_point,n=knee_side_exit(leg,lane)
        outer=np.linalg.norm((end_point-origin)[[0,2]])
        span=abs(end_point[1])-station
        # The contact lanes have distinct azimuths on the keyed plug.
        moving_phase=math.atan2(-n[2],n[0])+math.radians(angle-30.)
    else:moving_phase=phase+theta
    a=origin+station*axis+r*radial(phase); b=origin+(station+span)*axis+outer*radial(moving_phase)
    limit=math.radians(extent)
    if not rear:limit+=abs(moving_phase-phase-theta)
    max_chord=math.sqrt(span**2+(outer-r)**2+4*outer*r*math.sin(limit/2)**2)
    lift=(outer+r)/2*(1-math.cos(limit/2))+3.
    rr=(max_chord**2/4+lift**2)/(2*lift); length=2*rr*math.asin(max_chord/(2*rr))
    along=unit(b-a)
    v=radial(phase+theta/2)
    if rear:v=unit(v-along*(v@along))
    else:
        # A bend plane with zero X lift keeps the whole moving cable
        # behind the camera fascia at every pitch and roll.
        v=unit(np.cross(along,np.array([1.,0.,0.])))
        if v[2]>0:v=-v
    h=brentq(lambda k:math.sin(k)/k-np.linalg.norm(b-a)/length,1e-7,math.pi-1e-7)
    rr=length/(2*h);mid=(a+b)/2
    return Arc(a,mid-rr*math.cos(h)*v,b,mid+rr*(1-math.cos(h))*v,rr,2*h)

def crossing_factory(kin,q,t):
    for original in routed_crossings(kin,q,t):
        if original.joint=="roll":
            if original.leg[0]=="F" and ("Knee" in original.name or original.name=="FLRollCAN"):
                from harness_crossings import outward_bow,roll_clock_axis
                leg=original.leg; lane=4 if original.name.endswith("CAN") else 2 if original.name.endswith("Positive") else 3
                travel=q[leg][0]*LEGS[leg][1]
                if original.name=="FLRollCAN":
                    # Keep the moving hip-feed endpoint. Bring only the fixed
                    # clip inward to clear the loaded thigh at negative tuck.
                    a=outward_bow(roll_clock_axis(leg),116.+4.7*lane,85.,53.5,-107.,travel+2.,64.)
                else:a=outward_bow(roll_clock_axis(leg),116.+4.7*lane,85.,53.5,-102.,travel-11.,73.)
                yield Crossing(original.name,leg,"roll",original.diameter,a)
            else:yield original
            continue
        leg=original.leg
        lane=("KneePositive","KneeReturn","CAN").index(original.name.split("Pitch")[1])
        if leg[0]=="F":
            from cylinder_bow import crossing
            yield crossing(leg,lane,q[leg][1],t[kin.J[leg+"_hip"]["a"]],knee_side_exit(leg,lane))
            continue
        a=pitch(leg,lane,q[leg][1]).transformed(t[kin.J[leg+"_hip"]["a"]])
        yield Crossing(original.name,leg,"pitch",original.diameter,(a,))

def underside(leg,a,b,wire):
    # Develop the lower forward-to-aft tangent path around the swept knee
    # ring. The two tangents meet a helix with exactly the same pitch.
    x=-221.9; r=44+2.75+POWER_OD/2
    u=a[[0,2]]-[x,0.]; v=b[[0,2]]-[x,0.]
    if np.linalg.norm(u+(v-u)*np.clip(-u@(v-u)/((v-u)@(v-u)),0,1))>=r:
        return ((a,b),)
    alpha=math.atan2(u[1],u[0])-math.acos(r/np.linalg.norm(u))
    beta=math.atan2(v[1],v[0])+math.acos(r/np.linalg.norm(v))
    angle=-((alpha-beta)%math.tau)
    la,lb=(math.sqrt(z@z-r*r) for z in (u,v));s=(b[1]-a[1])/(la+r*abs(angle)+lb)
    curve=Helix(x,r,a[1]+la*s,s,alpha,angle);p,q=curve.sample(1)
    return ((a,p),curve,(q,b))

def contact_tail(name,leg,frame,point,p,m,diam,wire):
    from dataclasses import replace
    from motor_terminals import MATE_DEPTH as old_depth
    if name.startswith("PortFRRoll"):
        direction=np.array([-1.,0.,0.]);off=p.powers[0] if wire=="Positive" else p.powers[1] if wire=="Return" else -4.85
        b=p.mouth+11.8*p.outward+off*p.tangent+2.1*direction
        if wire=="CAN":
            h=unit(np.array([0.,1.,-.32]));r=5*diam;center=b+r*h;q=center+r*direction
            turn=q+18*h;approach=turn.copy();approach[0]=point[0]-19.
            sections=(*poly([point,approach,turn,q],diam),arc(q,b,center,-np.cross(direction,h)))
            return Tail(name,leg,frame,diam,sections,m)
        p=replace(p,mouth=b-old_depth*direction-off*p.tangent,outward=direction)
        return fixed_port_tail(name,leg,frame,np.asarray(point),p,diam,wire,m)
    p=replace(p,mouth=p.mouth+(MATE_DEPTH-old_depth)*p.outward)
    t=fixed_port_tail(name,leg,frame,np.array(point),p,diam,wire,m)
    if t is None:raise ValueError(("no port tangent",name,point,end(p,wire)))
    return t

def logic_path(leg,p,m):
    sx,sy=LEGS[leg];n=list(LEGS).index(leg)+1
    # 0.5 mm of first exposed jacket beyond the modeled GH housing.
    board=BOARDS["Logic"];a=np.array(board.ref(f"J_CAN_BUS_{n}",7.1))
    r=5*CAN_OD;xx=np.array([1.,0.,0.]);c=a+r*xx
    mid=a+2*r*xx
    header=arc(a,mid,c,np.array([0.,1.,0.]))
    b=end(p,"CAN");lip=b+20*p.outward
    if sx>0:
        # At the upper/outboard port, approach from the side opening.
        # Traverse below the bay floor and rise along the exposed side.
        b=p.mouth+11.8*p.outward-4.85*p.tangent-np.array([2.1,0.,0.])
        if sy<0:
            # Turn at the rear wall of the plug. This carries the cable
            # inboard before the tucked thigh reaches the roll back plane.
            u=np.array([-1.,0.,0.]);h=np.array([0.,-float(sy),0.])
            c=b+r*h;q=c+r*u
            y=q[1]-sy*22.
            v=[mid,[mid[0],mid[1],12.],[q[0],y,12.],[q[0],y,q[2]],q]
            return Tail("LogicToRoll"+leg,leg,"rollfixed",CAN_OD,
                        (header,*poly(v,CAN_OD),arc(q,b,c,-np.cross(u,h))),m)
        v=[mid,[mid[0],mid[1],12.],[mid[0],b[1],12.],[mid[0],b[1],b[2]],b]
    else:
        y=-sy*82.
        v=[mid,[mid[0],mid[1],14.],[mid[0],y,14.],[-44.,y,31.],
            [-68.,-sy*48.,32.],[-86.,-sy*35.,31.],
            [lip[0],-sy*18.,lip[2]+11.],lip,b]
    return Tail("LogicToRoll"+leg,leg,"rollfixed",CAN_OD,(header,*poly(v,CAN_OD)),m)

def harness(kin):
    from fixed_design import fixed_design
    fixed=fixed_design()[0]
    q={l:(0.,30.,-60.) for l in LEGS}
    bows={v.name:v for v in crossing_factory(kin,q,kin.deltas(q))}
    tails=[];lengths={};issues=[]
    for leg,(sx,sy) in LEGS.items():
        wrap,_,_=hip_wrap(leg);tails.append(wrap)
        for role in ("Roll","Hip","Knee"):
            run=fixed["Fixed"+leg+role];release=np.array(run.points[-1]);trim=0.
            if role=="Roll" and sx<0:
                release,trim=rear_roll_release(run,layout()[leg+role][3])
            for wire in ("Positive","Return","CAN"):
                dia=CAN_OD if wire=="CAN" else POWER_OD
                group=ROLE[role][0];p,m=frontrear(leg+role)
                pieces=[]; move=[];a=release
                if role=="Roll":
                    if wire=="CAN":
                        a=bows[leg+"RollCAN"].arcs[0].start
                else:
                    bow=bows[leg+"Roll"+(role+wire if wire!="CAN" else wire)]
                    if wire!="CAN":
                        pieces.append(Tail("Race"+leg+role+wire,leg,"rollfixed",dia,((release,bow.arcs[0].start),)))
                    a=bow.arcs[-1].end;move.append(bow)
                    if role=="Knee":
                        pt=bows[leg+"Pitch"+(role+wire if wire!="CAN" else wire)]
                        if wire!="CAN":
                            b=pt.arcs[0].start
                            if sx<0:sects=underside(leg,a,b,wire)
                            else:
                                guide=np.array([a[0]+14.,sy*26.,-63.5])
                                sects=poly([a,guide,b],dia)
                            pieces.append(Tail("UnderCup"+leg+wire,leg,"carrier",dia,sects))
                        a=pt.arcs[-1].end;move.append(pt)
                name="Port"+leg+role+wire
                try:
                    if role=="Knee" and sx>0:pieces.append(knee_side_exit(leg,("Positive","Return","CAN").index(wire))[0])
                    else:pieces.append(contact_tail(name,leg,group,a,p,m,dia,wire))
                except ValueError as e:issues.append(str(e))
                tails.extend(pieces)
                if wire!="CAN" and pieces[-1].name==name:
                    lengths[leg+role+wire]=14+run.length-trim+sum(s.length for s in pieces+move)+MATE_DEPTH
        p,m=frontrear(leg+"Roll","upper")
        try:tails.append(logic_path(leg,p,m))
        except ValueError as e:issues.append(leg+" logic "+str(e))
    return tails,lengths,issues

if __name__=="__main__":
    import aft_clearance as aft
    k=aft.sources()[0]["Kin"](json.loads((HERE/"AftScene.json").read_text()))
    t,l,i=harness(k)
    print('lengths',l,'issues',i)
