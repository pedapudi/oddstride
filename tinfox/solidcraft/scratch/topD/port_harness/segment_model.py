"""Physical harness routes with one cable envelope per pair of anchors."""
from dataclasses import dataclass
import math
from functools import cached_property, lru_cache

import numpy as np
from scipy.optimize import brentq

from port_layout import (
    LEGS, MATE_THICKNESS, MATE_WIDTH, STOCK_KNEE_PORTS, STROKE,
    WITHDRAWAL_CLEARANCE, bounds,
)
from port_routes import CAN_OD, POWER_OD, Tail, arc, frontrear, poly, unit
from harness_crossings import Arc, PITCH_LIMITS, outward_bow, pitch_clock_axis, roll_clock_axis
from cylinder_bow import dog_length

PWR={"Roll":("Roll +","Roll −"),"Hip":("Hip +","Hip −"),"Knee":("Knee +","Knee −")}
CAN=("CAN-H/L twisted pair",)
ROLL_CORES=PWR["Hip"]+PWR["Knee"]+CAN
PITCH_CORES=PWR["Knee"]+CAN
FRONT_MOVING_GUIDE_R=49.34

def plug_depth(leg,role,lower,motion_rev=False):
    if role=="Hip":
        if lower and motion_rev:
            return 15.85 if leg.startswith("F") else 24.5
        if not lower and motion_rev:
            return 11.8
        return 18.5 if lower else (11.8 if leg.startswith("R") else 12.7)
    if role=="Knee":
        if motion_rev=="anchors" and STOCK_KNEE_PORTS:
            return 17.25 if leg.startswith("F") else 14.15
        if motion_rev=="anchors" and leg.startswith("F"):
            return 17.25
        return 12.6 if leg.startswith("F") else 12.15 if motion_rev=="anchors" else 11.8
    if lower and motion_rev=="anchors":
        return 11.8
    return 11.8 if lower and leg!="FL" else 12.7


def pull_eye():
    """Outer envelope of the front-right axial pull lug on the overmold."""
    depth=plug_depth("FR","Hip",True,True)
    return depth-1.5,depth+5.,4.2,2.


def core_od(name):
    return CAN_OD if name.startswith("CAN") else POWER_OD

def packing(conductors):
    return {1:1.,2:.50}.get(len(conductors),.55)

def diameter(conductors):
    return math.sqrt(sum(core_od(w)**2 for w in conductors)/packing(conductors))

@dataclass(frozen=True)
class Segment:
    leg: str
    start: str
    end: str
    conductors: tuple
    sections: tuple
    frame: str
    attached: tuple=()
    sleeve_wall: float=0.

    @property
    def name(self):
        return self.leg+self.start+"To"+self.end
    @property
    def diameter(self):
        return diameter(self.conductors)
    @property
    def envelope_diameter(self):
        return self.diameter+2.*self.sleeve_wall
    @property
    def required_radius(self):
        return 5*max(core_od(w) for w in self.conductors)
    @property
    def length(self):
        return self.tail().length
    @property
    def radius(self):
        return self.tail().radius
    def tail(self):
        return Tail(self.name,self.leg,self.frame,self.diameter,self.sections)

@dataclass(frozen=True)
class DevelopedArc:
    cylinder: tuple
    axial: float
    circumferential: float
    radius_2d: float
    angle: float
    clockwise: float
    reverse: bool
    transform: np.ndarray
    @property
    def radius(self):
        return 1/math.hypot(1/self.radius_2d,1/self.cylinder[-1])
    @property
    def length(self):
        return self.radius_2d*self.angle
    def sample(self, steps):
        origin,axis,u,v,r=self.cylinder
        parameter=np.linspace(0.,1.,steps+1)
        if self.reverse:parameter=1.-parameter
        alpha=self.angle*parameter
        sense=-1. if self.reverse else 1.
        at=self.axial+sense*self.radius_2d*np.sin(alpha)
        clock=(self.circumferential+sense*self.clockwise*2*self.radius_2d*np.sin(alpha/2)**2)/r
        points=origin+at[:,None]*axis+r*(np.cos(clock)[:,None]*u+np.sin(clock)[:,None]*v)
        return points@self.transform[:3,:3].T+self.transform[:3,3]


@dataclass(frozen=True)
class ConicalGuide:
    """Develop a shallow conical clearance surface into a plane."""
    axis: tuple
    axial: float
    initial_clock: float
    slope: float

    @property
    def half_angle_sine(self):
        return self.slope/math.hypot(1.,self.slope)

    @property
    def minimum_radius(self):
        return self.axis[-1]

    @property
    def slant(self):
        return self.minimum_radius/self.half_angle_sine

    def end(self,span,deflection):
        angle=deflection*self.half_angle_sine
        length=self.slant+span*math.hypot(1.,self.slope)
        return np.array([length*math.cos(angle)-self.slant,length*math.sin(angle)]),angle

    def sample(self,at,offset,transform):
        origin,axis,u,v,initial=self.axis
        radial=self.slant+at
        slant=np.hypot(radial,offset)
        depth=(slant-self.slant)/math.hypot(1.,self.slope)
        radius=initial+self.slope*depth
        clock=self.initial_clock+np.arctan2(offset,radial)/self.half_angle_sine
        x=radius*np.cos(clock)
        z=radius*np.sin(clock)
        pts=origin+(self.axial+depth)[:,None]*axis+x[:,None]*u+z[:,None]*v
        return pts@transform[:3,:3].T+transform[:3,3]


def measured_radius(section,length):
    points=section.sample(max(28,math.ceil(length/.14)))
    a,b=np.diff(points[:-1],axis=0),np.diff(points[1:],axis=0)
    area=2.*np.linalg.norm(np.cross(a,b),axis=1)
    lengths=np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(a+b,axis=1)
    return float(np.divide(lengths,area,out=np.full_like(area,np.inf),where=area>1.e-12).min())


@dataclass(frozen=True)
class DevelopedLine:
    cylinder: tuple
    start: tuple
    end: tuple
    transform: np.ndarray

    @cached_property
    def length(self):
        return math.dist(self.start,self.end)

    @cached_property
    def radius(self):
        if isinstance(self.cylinder,ConicalGuide):
            return measured_radius(self,math.dist(self.start,self.end))
        axial,sweep=np.subtract(self.end,self.start)
        return math.inf if abs(sweep)<1.e-9 else self.cylinder[-1]*(1.+(axial/sweep)**2)

    @property
    def radius_2d(self):
        return self.radius

    def sample(self, steps):
        at,s=np.linspace(self.start,self.end,steps+1).T
        if isinstance(self.cylinder,ConicalGuide):
            return self.cylinder.sample(at,s,self.transform)
        origin,axis,u,v,r=self.cylinder
        clock=s/r
        pts=origin+at[:,None]*axis+r*(np.cos(clock)[:,None]*u+np.sin(clock)[:,None]*v)
        return pts@self.transform[:3,:3].T+self.transform[:3,3]


def turn_displacement(a,b,radius):
    sense=math.copysign(radius,b-a)
    return sense*np.array([math.sin(b)-math.sin(a),math.cos(a)-math.cos(b)])


@dataclass(frozen=True)
class TangentTurn:
    cylinder: tuple
    point: tuple
    entry: float
    exit: float
    radius_2d: float
    transform: np.ndarray

    @cached_property
    def radius(self):
        if isinstance(self.cylinder,ConicalGuide):
            return measured_radius(self,self.radius_2d*abs(self.exit-self.entry))
        return 1./math.hypot(1./self.radius_2d,1./self.cylinder[-1])

    @cached_property
    def length(self):
        return self.radius_2d*abs(self.exit-self.entry)

    def sample(self,steps):
        theta=np.linspace(self.entry,self.exit,steps+1)
        sense=math.copysign(self.radius_2d,self.exit-self.entry)
        at=self.point[0]+sense*(np.sin(theta)-math.sin(self.entry))
        offset=self.point[1]+sense*(math.cos(self.entry)-np.cos(theta))
        if isinstance(self.cylinder,ConicalGuide):
            return self.cylinder.sample(at,offset,self.transform)
        origin,axis,u,v,r=self.cylinder
        clock=offset/r
        pts=origin+at[:,None]*axis+r*(np.cos(clock)[:,None]*u+np.sin(clock)[:,None]*v)
        return pts@self.transform[:3,:3].T+self.transform[:3,3]


@lru_cache(12000)
def tangent_dogleg(span,shift,radius):
    """Two minimum-radius tangent turns and their common straight."""
    if shift<1.e-8:
        return 0.,span
    def departure(angle):
        return 2.*radius+(span*math.sin(angle)-2.*radius)/math.cos(angle)-shift
    angle=brentq(departure,0.,math.pi/2-1.e-7)
    straight=(span-2.*radius*math.sin(angle))/math.cos(angle)
    return angle,2.*radius*angle+straight


def short_pitch_bow(cylinder,a,b,ca,cb,extent,transform,end_radius=None):
    """Keep the same cable length as the two tangent legs open and close."""
    r=cylinder[-1]
    limit=5.*CAN_OD
    radius=limit/math.sqrt(1.-(limit/r)**2)+(.17 if end_radius is not None else .065)
    span=b-a
    if end_radius is None:
        finish_angle=0.
        shift=r*(cb-ca)
        destination=np.array([span,shift])
        length=tangent_dogleg(span,r*extent,radius)[1]+.65
        heading=math.copysign(tangent_dogleg(span,abs(shift),radius)[0],shift)
        point=np.array([a,r*ca])
    else:
        cylinder=ConicalGuide(cylinder,a,ca,(end_radius-r)/span)

        def direct(deflection):
            destination,finish_angle=cylinder.end(span,deflection)
            def remainder(heading):
                return destination-turn_displacement(0.,heading,radius)-turn_displacement(heading,finish_angle,radius)
            heading=brentq(lambda angle:remainder(angle)@[-math.sin(angle),math.cos(angle)],-1.55,1.55)
            length=np.linalg.norm(remainder(heading))+radius*(abs(heading)+abs(finish_angle-heading))
            return destination,finish_angle,heading,length

        destination,finish_angle,heading,_=direct(cb-ca)
        length=direct(extent)[-1]+.45
        point=np.zeros(2)
    along=np.array([math.cos(heading),math.sin(heading)])
    lateral=np.array([-along[1],along[0]])

    def legs(angle):
        u,v=heading-angle,heading+angle
        remaining=destination-turn_displacement(0.,u,radius)-turn_displacement(u,v,radius)-turn_displacement(v,finish_angle,radius)
        total=remaining@along/math.cos(angle)
        difference=remaining@lateral/math.sin(angle)
        return (total-difference)/2.,(total+difference)/2.,u,v

    def sections(angle):
        first,second,u,v=legs(angle)
        pos=point
        spans=[]
        for entry,exit,straight in ((0.,u,first),(u,v,second),(v,finish_angle,0.)):
            if abs(exit-entry)>1.e-7:
                spans.append(TangentTurn(cylinder,tuple(pos),entry,exit,radius,transform))
                pos=pos+turn_displacement(entry,exit,radius)
            if abs(straight)>1.e-7:
                finish=pos+straight*np.array([math.cos(exit),math.sin(exit)])
                spans.append(DevelopedLine(cylinder,tuple(pos),tuple(finish),transform))
                pos=finish
        return tuple(spans)

    angle=brentq(lambda d: sum(s.length for s in sections(d))-length,1.e-6,math.pi/2-1.e-5)
    if min(legs(angle)[:2])<0.:
        raise ValueError("The moving pitch span has no straight tangent between turns")
    return sections(angle)

@dataclass(frozen=True)
class GuardLane:
    """Radial crossover lane, feathering into both terminal datums."""
    section: object
    origin: np.ndarray
    station: float
    span: float
    route_length: float
    lift: float
    transition: float
    start: float=38.
    direction: np.ndarray | None=None

    def sample(self, steps):
        path=(self.section.sample(steps) if hasattr(self.section,"sample")
              else np.linspace(*self.section,steps+1))
        s=self.station+np.linspace(0.,self.span,steps+1)
        t=np.clip(np.minimum(s-self.start,self.route_length-s)/self.transition,0.,1.)
        offset=self.lift*t**3*(10.+t*(-15.+6.*t))
        if self.direction is not None:
            return path+offset[:,None]*self.direction
        radial=path-self.origin
        radial[:,1]=0.
        return path+offset[:,None]*radial/np.linalg.norm(radial,axis=1)[:,None]

    @property
    def length(self):
        return float(np.linalg.norm(np.diff(self.sample(180),axis=0),axis=1).sum())

    @property
    def radius(self):
        points=self.sample(max(30,math.ceil(self.span/.15)))
        a,b=np.diff(points[:-1],axis=0),np.diff(points[1:],axis=0)
        area=np.linalg.norm(np.cross(a,b),axis=1)
        circles=np.divide(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(a+b,axis=1),
                          2.*area,out=np.full_like(area,np.inf),where=area>1.e-10)
        return float(circles.min())

    @property
    def radius_2d(self):
        return self.radius


def stagger_guard(leg,path,motion_rev=False):
    if leg!="RR":
        return path
    spans=[Tail("",leg,"carrier",CAN_OD,(s,)).length for s in path]
    stations=np.cumsum([0.,*spans])
    origin=pitch_clock_axis(leg)[0]
    lift=-9.5 if motion_rev else CAN_OD+2.+1.4
    transition=3.*5.*CAN_OD
    # The centre-plane transfer is inboard of the carrier rim. On
    # the right it passes inside the left lead's cylindrical lane.
    start=105. if motion_rev else 38.
    return tuple(GuardLane(s,origin,stations[i],span,stations[-1],lift,transition,start)
                 for i,(s,span) in enumerate(zip(path,spans)))


def lane_window(leg,path,lift,transition,start,stop=None,direction=None):
    spans=[Tail("",leg,"carrier",CAN_OD,(s,)).length for s in path]
    stations=np.cumsum([0.,*spans])
    end=stations[-1] if stop is None else stop
    origin=pitch_clock_axis(leg)[0]
    return tuple(GuardLane(s,origin,stations[i],span,end,lift,transition,start,direction)
                 for i,(s,span) in enumerate(zip(path,spans)))


def developed_bow(cylinder,a,b,clock_a,clock_b,maximum_departure,slack_side,transform):
    r=cylinder[-1]
    half=(b-a)/2
    s0=r*clock_a
    s1=r*clock_b
    center=(s0+s1)/2
    # The maximum separation determines the fixed cut length. The
    # equation allocates the same length into two tangent offsets.
    length=2*dog_length(half,r*maximum_departure/2)+.8
    def excess(offset):
        mid=center+slack_side*offset
        return dog_length(half,mid-s0)+dog_length(half,s1-mid)-length
    mid=center+slack_side*brentq(excess,0.,length)
    result=[]
    for y,z,sy,sz in ((a,(a+b)/2,s0,mid),((a+b)/2,b,mid,s1)):
        shift=sz-sy
        if abs(shift)<1e-8:shift=1e-8
        bend=(half**2+shift**2)/(4*abs(shift))
        angle=2*math.atan(abs(shift)/half)
        result.extend(DevelopedArc(cylinder,station,s,bend,angle,np.sign(shift),reverse,transform)
                      for station,s,reverse in ((y,sy,False),(z,sz,True)))
    return tuple(result)

def endpoints(path):
    first,last=path[0],path[-1]
    return (first.sample(1)[0] if hasattr(first,"sample") else first[0],
            last.sample(1)[-1] if hasattr(last,"sample") else last[-1])

@lru_cache(None)
def pitch_register(leg,motion_rev=False):
    # Locate the knee anchor from the contact-pattern centroid and the
    # carrier envelope. The fanout needs a further .85 mm allowance
    # where the jacket starts bending toward the port.
    origin,axis,x,z=pitch_clock_axis(leg)
    moving_radius=44.+2.+diameter(PITCH_CORES)/2+.85
    if motion_rev=="anchors" and leg.startswith("F"):
        moving_radius=FRONT_MOVING_GUIDE_R
    radius=moving_radius
    if motion_rev=="anchors" and leg.startswith("F"):
        # The developed bow turns away from the fascia before it
        # reaches the wider side of the carrier's bearing shoulder.
        radius=48.41
    # Keep the front bow register while the takeoff aligns to the stock opening.
    p,_=frontrear(leg+"Knee",stock_knee_ports=False)
    offsets=(*p.powers,-4.85)
    exit_depth=plug_depth(leg,"Knee",True,motion_rev if leg.startswith("F") or STOCK_KNEE_PORTS else False)
    contact=p.mouth+exit_depth*p.outward+sum(offsets)/len(offsets)*p.tangent
    d=contact-origin
    phi_b=math.atan2(d@z,d@x)
    low,high=PITCH_LIMITS[leg.startswith("R")]
    phi_a=(math.radians((47.2 if leg=="FL" else 47.) if motion_rev=="anchors" else 47. if leg=="FL" else 46.5 if motion_rev else 50.) if leg.startswith("F") else
           phi_b+math.radians((high+low)/2-30.-(12. if leg=="RR" else 0.)))
    # The mating contacts share one guide after their axial fanout.
    # Its distance from the plug follows the largest two-arc setback.
    on_cylinder=origin+moving_radius*(math.cos(phi_b)*x+math.sin(phi_b)*z)
    front=motion_rev=="anchors" and leg.startswith("F")
    pins=knee_pin_origins(on_cylinder,p,True) if front else (on_cylinder,)*len(offsets)
    radial_offsets=[np.linalg.norm((p.mouth+exit_depth*p.outward+off*p.tangent-pin)[[0,2]])
                    for off,pin in zip(offsets,pins)]
    radii=[5.*core_od(w)+.12 for w in (*PWR["Knee"],*CAN)] if front else [5.*CAN_OD+.35]*len(offsets)
    separation=max(math.sqrt(4*r*h-h*h) for h,r in zip(radial_offsets,radii))
    end=abs(p.mouth[1])-2.1-separation
    # The front clips sit outboard of the two CAN turnarounds.
    # Keeping both ends of the bows on their own sides leaves room
    # for a full-radius return to the fixed axial clip tangent.
    return (origin,axis,x,z,radius),end-55.5,end,phi_a,phi_b,(low,high)

def flex_segments(kin, q, transforms, motion_rev=False):
    for leg,(fore,side) in LEGS.items():
        if fore>0:
            # Front frame, pan and R49.25 skin define the underside lane.
            r=49.25+diameter(ROLL_CORES)/2+2.+.4
            first=124.; span=76.; clock=-104.; bias=0.
        else:
            # Rear path follows the lower outer shoulder beyond the
            # pack bridge and exits just outboard of the retainer.
            r=65.5; first=84.25; span=95. if motion_rev else 92.; clock=-43.; bias=3.
        roll=outward_bow(roll_clock_axis(leg),first,span,r,clock,q[leg][0]*side+bias,62.+abs(bias))
        yield Segment(leg,"RollFixed","RollMoving",ROLL_CORES,roll,"roll")
        cyl,ya,yb,ca,cb,(lower,upper)=pitch_register(leg,motion_rev)
        extent=max(abs(ca-cb-math.radians(v-30.)) for v in (lower,upper))
        hip=transforms[kin.J[leg+"_hip"]["a"]]
        slack=-1. if motion_rev and fore>0 else 1.
        phase=cb+math.radians(q[leg][1]-30.)
        pitch=(short_pitch_bow(cyl,ya,yb,ca,phase,extent,hip,FRONT_MOVING_GUIDE_R)
               if motion_rev=="anchors" and fore>0 else
               developed_bow(cyl,ya,yb,ca,phase,extent,slack,hip))
        sleeve=.15 if motion_rev and fore>0 else 0.
        yield Segment(leg,"PitchFixed","PitchMoving",PITCH_CORES,pitch,"pitch",sleeve_wall=sleeve)

def parallel_offset(a,b,axis):
    """Join two axial tangents by a symmetric pair of circular bends."""
    displacement=b-a
    along=float(displacement@axis)
    shift=displacement-along*axis
    offset=np.linalg.norm(shift)
    if offset<1e-8:
        return ((a,b),)
    if along<=0:raise ValueError("An axial offset needs a positive tangent span")
    side=shift/offset
    radius=(along**2+offset**2)/(4*offset)
    normal=unit(np.cross(axis,side))
    middle=(a+b)/2
    return (arc(a,middle,a+radius*side,normal),arc(middle,b,b-radius*side,-normal))

def right_angle_tail(start, contact, axis, radius):
    """Turn from the guide tangent into the plug's tangential cable exit."""
    displacement=contact-start
    reach=float(displacement@axis)
    across=displacement-reach*axis
    length=float(np.linalg.norm(across))
    if min(length,reach)<radius-1.e-7:
        raise ValueError(f"Knee side exit lacks bend land: axial {reach:.3f}, lateral {length:.3f}, R{radius:.3f}")
    side=across/length
    entry=start+(reach-radius)*axis
    center=entry+radius*side
    end=center+radius*axis
    return ((start,entry),arc(entry,end,center,np.cross(axis,side)),(end,contact))


def one_arc_exit(a,b,tangent):
    d=b-a
    along=float(d@tangent)
    radial=d-along*tangent
    lateral=np.linalg.norm(radial)
    if lateral<1e-8:return ((a,b),)
    side=radial/lateral
    radius=(along**2+lateral**2)/(2*lateral)
    return (arc(a,b,a+radius*side,np.cross(tangent,side)),)

def tangent_departure(a,b,axis,radius):
    """Shortest tangent exit to a free anchor with a bounded bend."""
    direction=b-a
    side=unit(direction-(direction@axis)*axis)
    center=a+radius*side
    offset=b-center
    phase=math.atan2(offset@axis,offset@-side)-math.acos(radius/np.linalg.norm(offset))
    contact=center+radius*(-math.cos(phase)*side+math.sin(phase)*axis)
    return (arc(a,contact,center,np.cross(axis,side)),(contact,b))

def reversed_path(sections):
    return tuple(Arc(s.end,s.center,s.start,s.halfway,s.radius,s.angle)
                 if isinstance(s,Arc) else (s[1],s[0]) for s in sections[::-1])


def knee_pin_origins(guide,port,front=False):
    """Place the three jackets in the pitch bundle's terminal cross-section."""
    order=np.argsort((*port.powers,-4.85))
    # The wider outer row stays inside the bundle circle while moving
    # both outside jackets away from the carrier edge.
    offsets=((-1.48,-.35),(0.,1.64),(1.48,-.35))
    origins=[None]*3
    for pin,(lateral,radial) in zip(order,offsets):
        if front and pin==0:
            lateral-=math.copysign(.59,port.tangent[0])
            radial-=.10
        origins[pin]=guide+lateral*port.tangent+radial*port.outward
    return origins

def port_fanout(leg,role,guide,port,motion_rev=False):
    from port_layout import MATE_DEPTH
    # A terminal comb packs the three wires before they leave the
    # socket. Each pin has its own tangent axial offset inside the comb.
    offsets=np.array([*port.powers,-4.85])
    center=float(offsets.mean())
    outward=port.outward
    lip=port.mouth+MATE_DEPTH*port.outward
    if role=="Hip":
        outward=np.array([0.,float(LEGS[leg][1]),0.])
        # Back of the radial adapter clears the carrier's R44 rim
        # before the axial exit starts. The cable needn't pass through
        # the motor/carrier gap to reach the outboard guide.
        lip=port.mouth+plug_depth(leg,role,True,motion_rev)*port.outward+2.1*outward
    elif role=="Roll" and (motion_rev=="anchors" or leg!="FL"):
        outward=np.array([-float(LEGS[leg][0]),0.,0.])
        # The front-right lead leaves through the axial wall of the
        # right-angle cap, ahead of the radial solder-terminal tips.
        depth=8.7 if STOCK_KNEE_PORTS and motion_rev=="anchors" and leg=="FR" else 11.8
        lip=port.mouth+depth*port.outward+2.1*outward
        if motion_rev=="anchors" and leg.startswith("F"):
            # Clock the jacket takeoff toward the fixed comb so no
            # section reverses toward the folding leg.
            target=guide-lip
            outward=unit(target-(target@port.outward)*port.outward)
    radius=5*CAN_OD+.3
    widths=np.abs(offsets-center)
    terminal_lift=np.zeros(3)
    packed_offsets=np.zeros((3,3))
    if role=="Hip" and motion_rev:
        # Keep the low port thin at its centre-plane sweep. The wires
        # move onto the outer guard lane during the axial fanout.
        height=12.4 if leg.startswith("F") else 3.65
        terminal_lift=height*port.outward
        if leg.startswith("F") and motion_rev=="anchors":
            terminal_lift-=math.copysign(6.,port.tangent[0])*port.tangent
            across=unit(port.tangent-(port.tangent@outward)*outward)
            radial=unit(port.outward-(port.outward@outward)*outward)
            for pin,(u,v) in zip(np.argsort(offsets),((-1.48,-.35),(0.,1.64),(1.48,-.35))):
                packed_offsets[pin]=u*across+v*radial
        widths=np.hypot(widths,height)
    if motion_rev=="anchors":
        transverse=(center-offsets)[:,None]*port.tangent+terminal_lift+packed_offsets
        projection=transverse@outward
        widths=np.linalg.norm(transverse-projection[:,None]*outward,axis=1)
        span=float((np.sqrt(4*radius*widths-widths**2)-projection).max())
    else:
        span=float(np.sqrt(4*radius*widths-widths**2).max())
    throat=lip+center*port.tangent+span*outward+terminal_lift
    if role=="Hip" and leg.startswith("R"):
        # Turn toward the roll joint before leaving the outboard side
        # of the hip so the free end misses the upper knee port.
        longitudinal=np.array([1.,0.,0.])
        radius=5.*CAN_OD+1.5
        elbow_end=throat+radius*(outward+longitudinal)
        elbow=arc(throat,elbow_end,throat+radius*longitudinal,np.cross(outward,longitudinal))
        takeoff=(tangent_departure(elbow_end,guide,longitudinal,5.*CAN_OD+1.5)
                 if motion_rev else one_arc_exit(elbow_end,guide,longitudinal))
        trunk=reversed_path((elbow,*takeoff))
    elif role=="Roll" and motion_rev=="anchors":
        trunk=reversed_path(tangent_departure(throat,guide,outward,5.*CAN_OD))
    else:
        trunk=reversed_path(one_arc_exit(throat,guide,outward))
    pins=[parallel_offset(throat+packing,lip+off*port.tangent,-outward)
          for off,packing in zip(offsets,packed_offsets)]
    return trunk,pins

def front_hip_can(leg,anchor,motion_rev=False):
    from cylinder_bow import FeedArc, axial_shift, feed
    from port_routes import end
    p,m=frontrear(leg+"Hip","upper")
    a=end(p,"CAN")
    root=pitch_clock_axis(leg)[0].copy()
    root[1]=a[1]
    n=np.array([0.,1.,0.])
    radius=5*CAN_OD
    guard=pitch_register(leg,motion_rev)[0][-1]
    c=a+radius*np.cross(n,p.outward)
    offset=c-root
    e=unit(offset)
    projection=(guard-radius)/np.linalg.norm(offset)
    normal=projection*e+math.sqrt(1.-projection**2)*np.cross(n,e)
    u=c+radius*normal
    v=root+guard*normal
    sy=LEGS[leg][1]
    rr=15.1 if motion_rev=="anchors" else 13.6
    clock=math.atan2(-anchor[2],anchor[0]-root[0])
    if motion_rev=="anchors" and leg=="FL":
        # Cross the carrier shoulder outside its cheek before
        # moving inboard around the low quadrant of the pitch guide.
        axis=np.array([0.,float(sy),0.])
        start=p.mouth+11.8*p.outward-4.85*p.tangent+2.1*axis
        radial=start-root
        radial[1]=0.
        reach=guard-np.linalg.norm(radial)
        radial=unit(radial)
        b=start+math.sqrt(4.*13.6*reach-reach**2)*axis+reach*radial
        s=guard*math.atan2(-radial[2],radial[0])
        turn_radius=16.5
        track_y=109.3
        shoulder=b+(track_y-turn_radius-abs(b[1]))*axis
        turn=FeedArc(leg,guard,np.array([s-turn_radius,abs(shoulder[1])]),np.array([turn_radius,0.]),math.pi/2)
        lead=turn.sample(1)[-1]
        approach=math.radians(190.)
        c=root.copy();c[1]=sy*track_y
        guide=c+guard*np.array([math.cos(approach),0.,-math.sin(approach)])
        path=(*parallel_offset(start,b,axis),(b,shoulder),turn,arc(lead,guide,c,-n),
              *feed(leg,guard,guide,anchor,clock=-1.,radius=15.9))
        # A shallow forward offset clears the roll retainer at the
        # back of the upper rail before the cable descends.
        length=Tail("",leg,"carrier",CAN_OD,path).length
        path=lane_window(leg,path,.84,24.,125.,184.,direction=np.array([1.,.75,0.]))
        path=lane_window(leg,path,-4.,32.,length-69.)
        if STOCK_KNEE_PORTS:
            path=lane_window(leg,path,-6.5,36.,148.,238.,direction=axis)
        return path,m
    # Leave the forward window before turning inboard, then feed the
    # axial guide below the optical housing. The two sides use separate
    # azimuths where the leads approach the centre plane.
    alpha=clock+rr/guard+math.radians(42. if motion_rev=="anchors" else 2.)
    if STOCK_KNEE_PORTS and motion_rev=="anchors":
        # Reach the aft angular lane at the high axial tier. The
        # low descent then clears the carrier's rear support.
        alpha=math.radians(126.5)
    departure=root+guard*np.array([math.cos(alpha),0.,-math.sin(alpha)])
    floor=abs(anchor[1])-rr
    axial=abs(a[1])
    lead=(arc(v,departure,root,n),)
    prefix=(arc(a,u,c,n),(u,v))
    if motion_rev:
        # The upper return must begin outboard of the centre-plane
        # sweep at high Z. The keyed right-angle takeoff reaches the
        # guard along the motor axis before turning around its rim.
        axis=np.array([0.,float(sy),0.])
        a0=p.mouth+plug_depth(leg,"Hip",False,True)*p.outward-4.85*p.tangent+2.1*axis
        radial=a0-root
        radial[1]=0.
        reach=guard-np.linalg.norm(radial)
        radial=unit(radial)
        throw=math.sqrt(4.*13.6*reach-reach**2)
        b=a0+throw*axis+reach*radial
        s=guard*math.atan2(-radial[2],radial[0])
        approach=b
        if motion_rev=="anchors":
            # Move axially past the knee terminals before turning
            # across the pitch guard. The turn clears their axial tier.
            shoulder_y=106.5 if STOCK_KNEE_PORTS else 99.
            approach=b+(shoulder_y-rr-abs(b[1]))*axis
        shoulder=FeedArc(leg,guard,np.array([s+rr,abs(approach[1])]),np.array([-rr,0.]),-math.pi/2)
        src=np.array([s+rr,abs(approach[1])+rr])
        hold=((b,approach),) if motion_rev=="anchors" else ()
        prefix=(*parallel_offset(a0,b,axis),*hold,shoulder)
        if leg=="FL":
            approach=math.radians(-5. if motion_rev=="anchors" else -30.)
            if motion_rev=="anchors":
                axial=28.
            start=root+guard*np.array([math.cos(approach),0.,-math.sin(approach)])
            start[1]=sy*axial
            path=(*prefix,*axial_shift(leg,guard,src,np.array([guard*approach,axial])),
                  *feed(leg,guard,start,anchor,radius=15.2 if motion_rev=="anchors" else 13.6))
            if motion_rev=="anchors":
                # Move the inboard turn behind the head-cradle land
                # while retaining the pitch clip's actual register.
                spans=[Tail("",leg,"carrier",CAN_OD,(s,)).length for s in path]
                stations=np.cumsum([0.,*spans])
                path=tuple(GuardLane(s,root,stations[i],span,stations[-1],-4.5,28.,stations[-1]-68.)
                           for i,(s,span) in enumerate(zip(path,spans)))
            return path,m
        axial=(106.5 if STOCK_KNEE_PORTS else 99.) if motion_rev=="anchors" else 48.
        if motion_rev=="anchors":
            c=root.copy();c[1]=sy*axial
            departure[1]=sy*axial
            lead=(arc(shoulder.sample(1)[-1],departure,c,n),)
        else:
            lead=axial_shift(leg,guard,src,np.array([guard*alpha,axial]))
    if motion_rev=="anchors":
        # Stay in the clear azimuth past the carrier's aft support,
        # then enter the clip in its own Z plane. Taking the last
        # turn in XY avoids dipping toward the opposing roll sweep.
        high_clock=math.radians(145. if STOCK_KNEE_PORTS else 135.5)
        turn=guard*(high_clock-alpha)
        first=FeedArc(leg,guard,np.array([guard*alpha,axial-turn]),np.array([0.,turn]),-math.pi/2)
        top=first.sample(1)[-1]
        bypass=()
        if STOCK_KNEE_PORTS:
            from dataclasses import replace
            start2=np.array([-abs(top[1]),guard*high_clock])
            finish2=np.array([-67.0,guard*math.radians(135.5)])
            def turn_coordinates(point):
                return np.array([point[1],-point[0]])
            bypass=tuple(replace(s,center=turn_coordinates(s.center),initial=turn_coordinates(s.initial))
                         for s in axial_shift(leg,guard,start2,finish2))
            top=bypass[-1].sample(1)[-1]
        forward=np.array([1.,0.,0.])
        normal=np.cross(forward,axis)
        terminal_radius=13.6
        lower_radius=14.5
        inlet=anchor-terminal_radius*(forward+axis)
        start=top.copy()
        start[1]=inlet[1]+lower_radius*sy
        center=start+lower_radius*forward
        exit=center-lower_radius*axis
        finish=arc(inlet,anchor,anchor-terminal_radius*forward,normal)
        path=(*prefix,*lead,first,*bypass,(top,start),arc(start,exit,center,normal),
              *parallel_offset(exit,inlet,forward),finish)
        return path,m
    folded=(axial-floor)/2
    fold=FeedArc(leg,guard,np.array([guard*alpha,axial-folded]),np.array([0.,folded]),-math.pi)
    elbow=FeedArc(leg,guard,np.array([guard*clock+rr,abs(anchor[1])]),np.array([0.,-rr]),-math.pi/2)
    floor_center=root.copy()
    floor_center[1]=sy*floor
    bottom=arc(fold.sample(1)[1],elbow.sample(1)[0],floor_center,-n)
    return (*prefix,*lead,fold,bottom,elbow),m

def rear_hip_can(leg,anchor):
    from cylinder_bow import FeedArc, axial_shift
    p,m=frontrear(leg+"Hip","upper")
    y=LEGS[leg][1]
    root=pitch_clock_axis(leg)[0]
    guard=pitch_register(leg)[0][-1]
    a=p.mouth+11.8*p.outward-4.85*p.tangent+[0.,2.1*y,0.]
    radial=a-root
    radial[1]=0.
    radial=unit(radial)
    reach=guard-np.linalg.norm((a-root)[[0,2]])
    turn_radius=13.6
    b=a+reach*radial+[0.,y*math.sqrt(4*turn_radius*reach-reach**2),0.]
    lead=parallel_offset(a,b,np.array([0.,y,0.]))
    s=guard*math.atan2(-radial[2],radial[0])
    rr=17. if leg=="RR" else 14.
    turn=FeedArc(leg,guard,np.array([s-rr,y*b[1]]),np.array([rr,0.]),math.pi/2)
    phi=math.atan2(-anchor[2],anchor[0]-root[0])
    start=np.array([rr-s,y*b[1]+rr])
    finish=np.array([-guard*phi-rr,y*anchor[1]-rr])
    if finish[0]<start[0]:finish[0]+=math.tau*guard
    from dataclasses import replace
    flip=np.array([-1.,1.])
    jog=tuple(replace(j,center=j.center*flip,initial=j.initial*flip,turn=-j.turn)
              for j in axial_shift(leg,guard,start,finish))
    final=FeedArc(leg,guard,(finish+[0.,rr])*flip,np.array([0.,-rr]),-math.pi/2)
    return (*lead,turn,*jog,final),m

def rear_logic(leg,port):
    from dfma_service import BOARDS
    from port_routes import end
    suffix=list(LEGS).index(leg)+1
    a=np.array(BOARDS["Logic"].ref(f"J_CAN_BUS_{suffix}",7.1))
    r=5*CAN_OD
    center=a+[r,0.,0.]
    mid=a+[2*r,0.,0.]
    up=np.array([0.,0.,r])
    normal=np.array([0.,1.,0.])
    if leg=="RR":
        # Stagger the two header returns in X while keeping the same
        # bend radius and peak height beneath the bay roof.
        extra=np.array([4.5,0.,0.])
        crest=center+up
        mid=mid+extra
        start=(arc(a,crest,center,normal),(crest,crest+extra),
               arc(crest+extra,mid,center+extra,normal))
    else:
        start=(arc(a,mid,center,normal),)
    b=end(port,"CAN")
    if leg=="RL":
        y=-90.
        level=17.1
        lip=b+20*port.outward
        path=[mid,[mid[0],mid[1],level],[mid[0],y,level],
              [-44.,y,31.],[-68.,-48.,32.],[-86.,-35.,31.],
              [lip[0],-18.,lip[2]+11.],lip,b]
    else:
        y=82.
        level=7.
        lip=b+15*port.outward
        path=[mid,[mid[0],mid[1],level],[mid[0],y,level],
              [-44.,y,31.],[-68.,48.,32.],[-86.,35.,37.],
              [lip[0]-15.,13.,37.],lip,b]
    return (*start,*poly(path,CAN_OD))

@lru_cache(None)
def static_segments(kin,motion_rev=False):
    from fixed_design import fixed_design
    from port_routes import logic_path
    fixed=fixed_design()[0]
    q={leg:(0.,30.,-60.) for leg in LEGS}
    flex={(s.leg,s.frame):endpoints(s.sections) for s in flex_segments(kin,q,kin.deltas(q),motion_rev)}
    result=[]
    def put(leg,start,end,wires,sections,frame="rollfixed",attached=(),sleeve=0.):
        result.append(Segment(leg,start,end,wires,tuple(sections),frame,attached,sleeve))
    for leg,(fore,side) in LEGS.items():
        rf,rm=flex[leg,"roll"]
        pf,pm=flex[leg,"pitch"]
        board={role:np.array(fixed["Fixed"+leg+role].points[0]) for role in PWR}
        if fore>0:
            first=board["Hip"].copy();first[1:]=[side*31.,-58.8]
            second=np.array([94.,side*36.,-61.2])
        else:
            first=board["Hip"].copy();first[1:]=[side*68.,-44.]
            second=board["Knee"].copy();second[1:]=[side*66.,-46.]
        for role,a in board.items():
            b=second if role=="Knee" else first
            if fore>0 and role=="Knee":
                path=tangent_departure(a,b,np.array([0.,0.,-1.]),5.*POWER_OD)
            elif fore>0:
                knee=np.array([a[0],a[1],b[2]])
                path=poly([a,knee,b],POWER_OD)
            else:
                path=one_arc_exit(a,b,np.array([0.,side,0.]))
            put(leg,role+"Outlet","Comb2" if role=="Knee" else "Comb1",PWR[role],path,
                attached=("Boot"+leg+role,))
        put(leg,"Comb1","Comb2",PWR["Roll"]+PWR["Hip"],((first,second),))
        race=(reversed_path(tangent_departure(rf,second,np.array([-fore,0.,0.]),5.*CAN_OD))
              if motion_rev else ((second,rf),))
        put(leg,"Comb2","RollFixed",ROLL_CORES,race)
        if fore>0:
            if motion_rev=="anchors":
                # Run beyond the lower hip exit, then approach the
                # pitch clip from the outer radial side of its sweep.
                # Enter under the inner edge of the carrier, behind
                # the pin fan-out and transverse to the moving bow.
                route=[rm,[206.,side*(18.8 if leg=="FL" else 16.5),-46.5 if leg=="FL" else -45.35]]
                if leg=="FL":
                    route.append([238.,side*14.65,-31.])
                undercup=poly([*route,pf],POWER_OD)
            elif motion_rev:
                # Stay outboard up to the plug's forward tangent plane,
                # then turn inboard through the fixed pitch clip.
                undercup=poly([rm,[rm[0]+34.,side*46.,-48.],pf],POWER_OD)
            else:
                undercup=poly([rm,[rm[0]+31.,side*42.,-55.],pf],POWER_OD)
        else:
            # Pass outside the pitch envelope until the last inboard
            # approach. The lower shelf clears the R44 ring and the
            # larger moving pitch bundle at the crossing.
            pitch_radius=pitch_register(leg)[0][-1]
            shelf=-(pitch_radius+(diameter(PWR["Knee"])+diameter(PITCH_CORES))/2+2.+4.)
            if STOCK_KNEE_PORTS and motion_rev=="anchors" and leg=="RR":
                # Put the jacket below the end of the full withdrawal
                # stroke, leaving the tolerance stack and 0.10 mm for
                # the two tessellated surfaces.
                port,_=frontrear("RRKnee")
                reach=plug_depth(leg,"Knee",True,motion_rev)+STROKE
                low=bounds(port,0.,reach,MATE_WIDTH,MATE_THICKNESS)[:,2].min()
                shelf=min(shelf,low-diameter(PWR["Knee"])/2-WITHDRAWAL_CLEARANCE-.10)
            y=26.
            if motion_rev:
                # Keep each rear bypass on its own side in a full
                # inward tuck. This half-plane bounds the 4.68 mm pair
                # through the rounded corner as well as its tangent legs.
                roll=math.radians(62.)
                register=abs(roll_clock_axis(leg)[0][1])
                margin=(diameter(PWR["Knee"])+2.)/2
                y=(margin-register*(1.-math.cos(roll))-shelf*math.sin(roll))/math.cos(roll)+1.5
            last=[-273.,side*31.,-51.] if motion_rev=="anchors" and leg=="RL" else [-254.,side*y,shelf]
            if STOCK_KNEE_PORTS and motion_rev=="anchors" and leg=="RL":
                shelf-=3.2
            undercup=poly([rm,[-205.,side*99.,shelf],last,pf],POWER_OD)
        put(leg,"RollMoving","PitchFixed",PWR["Knee"],undercup,"carrier")
        upper,upper_mate=frontrear(leg+"Roll","upper")
        logic=logic_path(leg,upper,upper_mate).sections if fore>0 else rear_logic(leg,upper)
        header=f"DFLogicJ_CAN_BUS_{list(LEGS).index(leg)+1}"
        put(leg,"LogicHeader","UpperRoll",CAN,logic,attached=(upper_mate,header))
        can_path,can_mate=front_hip_can(leg,pf,motion_rev) if fore>0 else rear_hip_can(leg,pf)
        can_path=stagger_guard(leg,can_path,motion_rev)
        sleeve=.15 if motion_rev and leg=="RR" else 0.
        put(leg,"UpperHip","PitchFixed",CAN,can_path,"carrier",(can_mate,),sleeve)
        for role,guidename,guide,frame in (("Roll","Comb2",second,"rollfixed"),
                                          ("Hip","RollMoving",rm,"carrier"),
                                          ("Knee","PitchMoving",pm,"thigh")):
            p,m=frontrear(leg+role)
            if role=="Knee" and fore>0 and motion_rev=="anchors" and STOCK_KNEE_PORTS:
                # Power and CAN exit the rigid side-entry cap together.
                # The pin breakout is inside the cap, after the cable bend.
                contact=p.mouth+plug_depth(leg,role,True,motion_rev)*p.outward
                contact=contact+2.5*math.copysign(1.,p.tangent[0])*p.tangent
                route=right_angle_tail(guide,contact,np.array([0.,side,0.]),5.*CAN_OD)
                put(leg,guidename,"KneeSideExit",PITCH_CORES,route,frame,(m,),.15)
                continue
            if role!="Knee":
                trunk,pins=port_fanout(leg,role,guide,p,motion_rev)
                socket=role+"Fanout"
                put(leg,guidename,socket,PWR[role]+CAN,trunk,frame)
            else:
                socket=guidename
                guide_port=frontrear(leg+"Knee",stock_knee_ports=False)[0] if STOCK_KNEE_PORTS else p
                pin_origins=knee_pin_origins(guide,guide_port,fore>0 and motion_rev=="anchors") if motion_rev else [guide]*3
            for lane,wire in enumerate((*PWR[role],*CAN)):
                label=("Positive","Return","CAN")[lane]
                if role=="Knee":
                    off=(*p.powers,-4.85)[lane]
                    exit_depth=plug_depth(leg,"Knee",True,motion_rev)
                    contact=p.mouth+exit_depth*p.outward+off*p.tangent+[0.,-2.1*side,0.]
                    axis=np.array([0.,side,0.])
                    sections=parallel_offset(pin_origins[lane],contact,axis)
                else:
                    sections=pins[lane]
                sleeve=.15 if fore>0 and motion_rev and role=="Knee" and lane==0 else 0.
                put(leg,socket,role+label,(wire,),sections,frame,(m,),sleeve)
    return tuple(result)

def power_lengths(kin,motion_rev=False):
    q={leg:(0.,30.,-60.) for leg in LEGS}
    all_segments=static_segments(kin,motion_rev)+tuple(flex_segments(kin,q,kin.deltas(q),motion_rev))
    result={}
    for leg in LEGS:
        for pair in PWR.values():
            for wire in pair:
                result[f"{leg} {wire}"]=26.7+sum(s.length for s in all_segments if s.leg==leg and wire in s.conductors)
    return result

