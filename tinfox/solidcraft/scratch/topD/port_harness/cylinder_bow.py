"""Inextensible S-bends developed on the pitch motor's clearance cylinder."""
import math
import numpy as np
from dataclasses import dataclass,replace
from scipy.optimize import brentq
from port_layout import cmd
from study import paint
from working_harness import PALETTE,LEGS

@dataclass(frozen=True)
class FeedArc:
    leg:str
    r:float
    center:np.ndarray
    initial:np.ndarray
    turn:float
    @property
    def radius_2d(self):return np.linalg.norm(self.initial)
    @property
    def radius(self):return 1/math.hypot(1/self.radius_2d,1/self.r)
    @property
    def length(self):return abs(self.turn)*self.radius_2d
    def sample(self,n):
        angle=np.linspace(0.,self.turn,n+1)
        u,v=self.initial
        s,y=self.center[:,None]+[u*np.cos(angle)-v*np.sin(angle),u*np.sin(angle)+v*np.cos(angle)]
        return np.column_stack((221.9*LEGS[self.leg][0]+self.r*np.cos(s/self.r),
                                LEGS[self.leg][1]*y,-self.r*np.sin(s/self.r)))
    def tangent(self, end):
        angle=self.turn if end else 0.
        u,v=self.initial
        ds=-u*math.sin(angle)-v*math.cos(angle)
        dy=u*math.cos(angle)-v*math.sin(angle)
        phi=(self.center[0]+u*math.cos(angle)-v*math.sin(angle))/self.r
        return np.sign(self.turn)*np.array([-math.sin(phi)*ds,LEGS[self.leg][1]*dy,-math.cos(phi)*ds])/self.radius_2d

def feed(leg,r,v,end,clock=1.,radius=13.6):
    # Develop the region on the motor guard into arc length and axial
    # distance. Two reverse turns shift inboard. A final quarter-circle
    # arrives at the pitch bow with its outward axial tangent.
    def developed(p):return np.array([r*math.atan2(-p[2],p[0]-221.9),abs(p[1])])
    a,b=developed(v),developed(end)
    a[0]*=clock;b[0]*=clock
    if b[0]<a[0]:b[0]+=math.tau*r
    pre=b-[radius,radius]
    arcs=(*axial_shift(leg,r,a,pre),
            FeedArc(leg,r,b- np.array([radius,0.]),np.array([0.,-radius]),math.pi/2))
    flip=np.array([clock,1.])
    return tuple(replace(x,center=x.center*flip,initial=x.initial*flip,turn=x.turn*clock) for x in arcs)

def axial_shift(leg,r,a,b):
    """Two tangent turns move the wire between parallel cylinder tracks."""
    ds,dy=b-a
    bend=(ds*ds+dy*dy)/(4*abs(dy))
    angle=2*math.atan2(dy,ds)
    offset=np.array([0.,math.copysign(bend,dy)])
    return (FeedArc(leg,r,a+offset,-offset,angle),
            FeedArc(leg,r,b-offset,(a-b)/2+offset,-angle))

@dataclass(frozen=True)
class CylindricalArc:
    leg:str
    r:float
    y:float
    s:float
    radius_2d:float
    turn:float
    sign:float
    reverse:bool
    transform:np.ndarray
    @property
    def radius(self):return 1/math.hypot(1/self.radius_2d,1/self.r)
    @property
    def length(self):return self.radius_2d*self.turn
    def sample(self,n):
        k=np.linspace(0.,1.,n+1)
        if self.reverse:k=1-k
        a=k*self.turn; sign=-1. if self.reverse else 1.
        y=self.y+sign*self.radius_2d*np.sin(a)
        phi=(self.s+sign*self.sign*2*self.radius_2d*np.sin(a/2)**2)/self.r
        z=np.column_stack((221.9*LEGS[self.leg][0]+self.r*np.cos(phi),LEGS[self.leg][1]*y,-self.r*np.sin(phi)))
        return z@self.transform[:3,:3].T+self.transform[:3,3]
    @property
    def start(self):return self.sample(1)[0]
    @property
    def end(self):return self.sample(1)[1]
    def tangent(self,end):
        phase=self.turn if bool(end)!=self.reverse else 0.
        direction=-1. if self.reverse else 1.
        phi=(self.s+direction*self.sign*self.radius_2d*(1.-math.cos(phase)))/self.r
        ds=self.sign*math.sin(phase)
        vector=np.array([-math.sin(phi)*ds,LEGS[self.leg][1]*math.cos(phase),-math.cos(phi)*ds])
        return self.transform[:3,:3]@vector

@dataclass(frozen=True)
class DevelopedBow:
    name:str
    leg:str
    diameter:float
    arcs:tuple
    joint:str="pitch"
    @property
    def length(self):return sum(a.length for a in self.arcs)
    def commands(self):
        # An interpolating spline is the display surface. Collision chords
        # and curvature are derived directly from the developed circles.
        path=self.name+"Curve";points=[]
        for a in self.arcs:
            p=a.sample(max(3,math.ceil(a.length/3)))
            points.extend(p if not points else p[1:])
        return [cmd("sketch.create3d",name=path),cmd("sketch.spline3d",points=np.array(points).tolist()),
            cmd("sketch.finish"),cmd("solid.pipe",path_sketch=path,path=["w1"],diameter=self.diameter,
            body_name=self.name)]+paint(self.name,PALETTE[self.leg],"PLA")

def dog_length(l,d):
    if abs(d)<1e-7:return l
    return (l*l+d*d)/abs(d)*math.atan(abs(d)/l)

def crossing(leg,lane,q,t,clip):
    _,end,n=clip
    rear=LEGS[leg][0]<0
    radius=math.hypot(end[0]-221.9*LEGS[leg][0],end[2]);yb=abs(end[1])
    ya=yb-55.
    half=(yb-ya)/2
    bclock=math.atan2(-n[2],n[0])+math.radians(q-30)
    if rear:
        limits=(16.052,149.)
        phase=bclock+math.radians(sum(limits)/2-q)
    else:
        limits=(-85.,80.)
        # Separate the two CAN turnarounds where they approach the chassis
        # centre. The developed tracks have a 7° circumferential stagger.
        phase=math.radians(80. if leg=="FL" else 87.) if lane==2 else math.radians(57.5)-math.atan2(n[0],-n[2])
    sa=radius*phase;sb=radius*bclock;sm=(sa+sb)/2
    # The clamped front joint travels from -85 to +80 degrees. Centre
    # the two guides on that range. One extra millimetre retains slack at
    # the stop and keeps the neutral doglegs on the lower side of the hip.
    max_delta=max(abs(sa-radius*(bclock+math.radians(limit-q))) for limit in limits)
    length=2*dog_length(half,max_delta/2)+1.
    direction=1. if rear else -1.
    sm+=direction*brentq(lambda h:dog_length(half,sm+direction*h-sa)+
                         dog_length(half,sb-sm-direction*h)-length,0.,length)
    ym=ya+half
    arcs=[]
    for y,s,Y,S in ((ya,sa,ym,sm),(ym,sm,yb,sb)):
        d=S-s
        l=Y-y
        # A straight is the circular limit. Its coordinate error is <1e-9.
        if abs(d)<1e-10:d=1e-10
        R=(l*l+d*d)/(4*abs(d)); angle=2*math.atan(abs(d)/l)
        for yy,ss,reverse in ((y,s,False),(Y,S,True)):
            arcs.append(CylindricalArc(leg,radius,yy,ss,R,angle,np.sign(d),reverse,t))
    return DevelopedBow(leg+"Pitch"+("KneePositive","KneeReturn","CAN")[lane],leg,(2.34,2.34,2.60)[lane],tuple(arcs))
