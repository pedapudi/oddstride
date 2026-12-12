"""Packed power pairs and their transitions to individual connector contacts."""
from dataclasses import dataclass, replace
from math import ceil, cos, hypot, sqrt
import numpy as np

from harness_crossings import Arc
from port_routes import race_sections, under_cup_sections

POWER_CORE = 2.34
POWER_PACKING = 0.50  # two equal tangent circles inside their minimum enclosing circle
POWER_OD = sqrt(2 * POWER_CORE**2 / POWER_PACKING)
# Paired cores lie side by side. The round envelope bounds the pair
# regardless of its clock, with tie heads located at discrete guides.
PAIR_OD = POWER_OD

def points(section, steps):
    return section.sample(steps) if hasattr(section, "sample") else np.linspace(*section,steps+1)

@dataclass(frozen=True)
class PairCenterline:
    """Corresponding guide stations define the shared between-core path."""
    left: object
    right: object

    def sample(self, steps):
        return (points(self.left, steps)+points(self.right, steps))/2

    @property
    def start(self):
        return self.sample(1)[0]

    @property
    def end(self):
        return self.sample(1)[-1]

    @property
    def length(self):
        return float(np.linalg.norm(np.diff(self.sample(100),axis=0),axis=1).sum())

    @property
    def radius(self):
        # Bundle centerline differential estimated from the two analytic curves.
        p=self.sample(max(50,ceil(self.length/.2)))
        a=np.diff(p[:-1],axis=0); b=np.diff(p[1:],axis=0)
        area=np.linalg.norm(np.cross(a,b),axis=1)
        r=np.divide(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)*np.linalg.norm(a+b,axis=1),
                    2*area, out=np.full(len(a),np.inf), where=area>1e-12)
        return float(r.min())

    @property
    def radius_2d(self):
        return self.radius

def pack_tails(tails):
    by_name={tail.name: tail for tail in tails}
    for tail in tails:
        if not tail.name.startswith(("Race","UnderCup")):
            yield tail
            continue
        if not tail.name.endswith("Positive"):
            continue
        root=tail.name.removesuffix("Positive")
        other=by_name[root+"Return"]
        a,b=(points(t.sections[0],1)[0] for t in (tail,other))
        x,y=(points(t.sections[-1],1)[-1] for t in (tail,other))
        start=(a+b)/2;end=(x+y)/2
        if root.startswith("UnderCup"):
            sections=under_cup_sections(tail.leg,start,end,"Pair",PAIR_OD)
        else:
            sections=race_sections(tail.leg,"Hip" if "Hip" in root else "Knee",start,end)
        yield replace(tail,name=root+"Pair",diameter=PAIR_OD,sections=sections)

@dataclass(frozen=True)
class FlexPair:
    name: str
    leg: str
    joint: str
    diameter: float
    arcs: tuple

    @property
    def length(self):
        return sum(s.length for s in self.arcs)

    def commands(self):
        return sampled_commands(self.name,self.leg,self.diameter,self.arcs)

def pack_bows(bows):
    lookup={v.name:v for v in bows}
    for bow in bows:
        if bow.name.endswith("CAN"):
            yield bow
        elif bow.name.endswith("Positive"):
            root=bow.name.removesuffix("Positive")
            other=lookup[root+"Return"]
            yield FlexPair(root+"Pair",bow.leg,bow.joint,PAIR_OD,
                           tuple(PairCenterline(a,b) for a,b in zip(bow.arcs,other.arcs,strict=True)))

def sampled_commands(name,leg,diameter,sections):
    from port_layout import cmd
    from study import paint
    from working_harness import PALETTE
    xy=[]
    for s in sections:
        p=points(s,max(3,ceil(getattr(s,"length",50)/4)))
        xy.extend(p if not xy else p[1:])
    key="Path"+name
    return [cmd("sketch.create3d",name=key),cmd("sketch.spline3d",points=np.array(xy).tolist()),
            cmd("sketch.finish"),cmd("solid.pipe",path_sketch=key,path=["w1"],diameter=diameter,
            body_name=name)]+paint(name,PALETTE[leg],"PLA")
