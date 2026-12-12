"""Cable centre-lines from the release bow anchors to the STEP port datums."""
import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from close_fixed import runs
from close_routes import FRONT_PITCH_CLOCK, routed_crossings
from harness_crossings import Arc, Crossing, pitch_clock_axis
from motor_terminals import CAN_OD, MATE_DEPTH, POWER_OD, installed_ports, unit
from study import cmd, paint
from working_harness import LEGS, PALETTE


@dataclass(frozen=True)
class Helix:
    axis_x: float
    radius_at_axis: float
    start_y: float
    slope: float
    phase: float
    angle: float

    @property
    def radius(self):
        return self.radius_at_axis*(1+self.slope**2)

    @property
    def length(self):
        return self.radius_at_axis*abs(self.angle)*math.hypot(1.,self.slope)

    def sample(self, n):
        fraction = np.linspace(0.,1.,n+1)
        phi = self.phase+self.angle*fraction
        r = self.radius_at_axis
        return np.column_stack((self.axis_x+r*np.cos(phi),
                   self.start_y+self.slope*r*abs(self.angle)*fraction, r*np.sin(phi)))


@dataclass(frozen=True)
class Tail:
    name: str
    leg: str
    frame: str
    diameter: float
    sections: tuple
    joined_mate: str | None = None

    @property
    def length(self):
        return sum(s.radius*s.angle if isinstance(s, Arc) else s.length if isinstance(s, Helix)
                   else np.linalg.norm(s[1]-s[0])
                   for s in self.sections)

    @property
    def radius(self):
        return min((s.radius for s in self.sections if isinstance(s, (Arc,Helix))), default=math.inf)

    def commands(self):
        name = "Path" + self.name
        steps = [cmd("sketch.create3d", name=name)]
        for section in self.sections:
            if isinstance(section, Arc):
                steps.append(cmd("sketch.arc3d", start=section.start.tolist(),
                                 through=section.halfway.tolist(), end=section.end.tolist()))
            elif isinstance(section, Helix):
                steps.append(cmd("sketch.spline3d",points=section.sample(20).tolist()))
            else:
                steps.append(cmd("sketch.line3d", points=[p.tolist() for p in section]))
        return steps + [cmd("sketch.finish"), cmd("solid.pipe", path_sketch=name,
                   path=[f"w{i+1}" for i in range(len(self.sections))],
                   diameter=self.diameter, body_name=self.name)] + paint(self.name, PALETTE[self.leg], "PLA")


def rear_bridge(name, leg, dia, a, b):
    # The direct chord penetrates the knee case. Unroll the exclusion
    # cylinder to get the shortest forward tangent–helix–tangent bypass.
    # Use the R44 ring, the moving-part gap, the wire radius and .25 stock.
    x = -221.9
    r = 44.+2.+dia/2+.25
    xa, xb = a[[0,2]]-[x,0.], b[[0,2]]-[x,0.]
    da, db = np.linalg.norm(xa), np.linalg.norm(xb)
    angle_a = math.atan2(xa[1],xa[0])+math.acos(r/da)
    angle_b = math.atan2(xb[1],xb[0])-math.acos(r/db)
    turn = (angle_b-angle_a)%math.tau
    t0, t1 = math.sqrt(da**2-r**2), math.sqrt(db**2-r**2)
    slope = (b[1]-a[1])/(t0+r*turn+t1)
    path = Helix(x,r,a[1]+slope*t0,slope,angle_a,turn)
    p, q = path.sample(1)
    return Tail(name,leg,"carrier",dia,((a,p),path,(q,b)))


def fixed_port_tail(name, leg, frame, a, port, diameter, contact, mate_name):
    # The back of the mated assembly ends on the withdrawal ray. Arrive
    # along that ray using a line and a tangent circle of at least 5 OD.
    offset = port.powers[0] if contact == "Positive" else port.powers[1] if contact == "Return" else -4.85
    b = port.mouth + MATE_DEPTH*port.outward + offset*port.tangent
    direction = -port.outward
    v = a-b
    bnormal = unit(v - (v @ direction)*direction)
    r = 5.*diameter
    choices = []
    for normal in (-bnormal, bnormal):
        center = b-r*normal
        delta = a-center
        span = np.linalg.norm(delta)
        if span <= r:
            continue
        h = (math.atan2(delta@direction, delta@normal)+math.acos(r/span)) % math.tau
        h -= math.tau
        if h < -math.pi:
            # A return that passes behind its required departure tangent
            # is not a short terminal approach and needs another guide.
            continue

        def at(t):
            return center + r*(normal*math.cos(t)+direction*math.sin(t))

        s = at(h)
        arc = Arc(s, center, b, at(h/2), r, -h)
        choices.append(Tail(name,leg,frame,diameter,((a,s),arc),mate_name))
    return min(choices, key=lambda t:t.length, default=None)


def front_bow(leg, i, q, outer):
    """A constant-length pitch bow with distinct inner and outer clip radii."""
    origin, axis, x, z = pitch_clock_axis(leg)
    radius = 51.
    span = 78.
    fixed_y = 23.5+3.2*i
    phase = math.radians(FRONT_PITCH_CLOCK)
    theta = math.radians(q+2.5)
    limit = math.radians(82.5)

    def radial(a):
        return math.cos(a)*x + math.sin(a)*z

    a = origin + fixed_y*axis + radius*radial(phase)
    b = origin + (fixed_y+span)*axis + outer*radial(phase+theta)
    # At full deflection the chord lies inside the protected annulus.
    # Project the mean radial direction orthogonally onto the chord plane.
    # Use its radial projection to preserve the specified outward lift.
    far_chord = math.sqrt(span**2+(outer-radius)**2+4*outer*radius*math.sin(limit/2)**2)
    far_lift = (outer+radius)/2*(1-math.cos(limit/2))+3.
    far_r = (far_chord**2/4+far_lift**2)/(2*far_lift)
    length = 2*far_r*math.asin(far_chord/(2*far_r))
    chord = b-a
    along = unit(chord)
    p = radial(phase+theta/2)
    p = unit(p-(p@along)*along)
    mid = (a+b)/2
    h = brentq(lambda v:math.sin(v)/v-np.linalg.norm(chord)/length, 1e-6, math.pi-1e-6)
    r = length/(2*h)
    return Arc(a,mid-r*math.cos(h)*p,b,mid+r*(1-math.cos(h))*p,r,2*h)


def knee_port(ports, anchor):
    return max(ports,key=lambda p:(anchor-p.mouth)@p.outward)


def front_clip_radii(ports):
    # Locate the moving guides just outside the tangent circle at the
    # mated backshell. The fixed lane centres retain their 3.2 mm spacing.
    radii = {}
    for leg in ("FL", "FR"):
        mates = ports[leg+"Knee"][3]
        origin = pitch_clock_axis(leg)[0]
        m = min(mates, key=lambda v:v.outward[2])
        s = float((m.mouth-origin)@m.outward) + MATE_DEPTH
        radii[leg] = tuple(s+5.*d+.25 for d in (POWER_OD, POWER_OD, CAN_OD))
    return radii


def shifted_crossings(radii):
    def make(kin, q, transforms):
        for cable in routed_crossings(kin, q, transforms):
            if cable.joint == "pitch" and cable.leg in radii:
                lane = ("KneePositive", "KneeReturn", "CAN").index(cable.name.split("Pitch")[1])
                group = kin.J[cable.leg+"_hip"]["a"]
                arc = front_bow(cable.leg, lane, q[cable.leg][1],
                                radii[cable.leg][lane]).transformed(transforms[group])
                yield Crossing(cable.name,cable.leg,cable.joint,cable.diameter,(arc,))
            else:
                yield cable
    return make


def routed_ports(fixed=None):
    if fixed is None:
        fixed = {r.name:r for r in runs()[0]}
    return installed_ports({leg:fixed["Fixed"+leg+"Roll"].points[-1] for leg in LEGS})


def rear_roll_release(run, mates):
    # Keep the straight raceway and release it earlier. The axial offset
    # from the plug is at least two CAN bend radii after wire offsets.
    # This makes room for the tangent circle even if the radial legs are
    # almost aligned with the centre of that circle.
    p, q = np.asarray(run.points[-2:])
    # CAN/PWR split uses at most 3.77 mm along X and the cable radius rule
    # has 0.25 mm of independent location allowance.
    stop_x = mates[0].mouth[0] + 2.*5.*CAN_OD + 3.77 + .25
    release = p+(q-p)*(stop_x-p[0])/(q[0]-p[0])
    return release, float(np.linalg.norm(q-release))


def study_paths(kin, *, shifted=True):
    q = {l:(0.,30.,-60.) for l in LEGS}
    fixed = {r.name:r for r in runs()[0]}
    ports = routed_ports(fixed)
    radii = front_clip_radii(ports)
    crossing_factory = shifted_crossings(radii) if shifted else routed_crossings
    bows = {c.name:c for c in crossing_factory(kin,q,kin.deltas(q))}
    tails, lengths, unresolved = [], {}, []

    def straight(name, leg, frame, dia, a, b):
        return Tail(name, leg, frame, dia, ((np.asarray(a),np.asarray(b)),))

    def record_tail(role, leg, wire, a, port_index, group, dia, suffix=""):
        tag = "MotorTail"+leg+role+wire+suffix
        port = ports[leg+role][3][port_index]
        name = "MatingEnvelope"+leg+role+str(port_index+1)
        tail = fixed_port_tail(tag,leg,group,a,port,dia,wire,name)
        if tail:
            tails.append(tail)
        else:
            unresolved.append(tag)
        return tail

    for leg in LEGS:
        for role in ("Roll", "Hip", "Knee"):
            run = fixed["Fixed"+leg+role]
            release = np.asarray(run.points[-1])
            trimmed = 0.
            if leg.startswith("R") and role == "Roll":
                release, trimmed = rear_roll_release(run,ports[leg+role][3])
            for wire in ("Positive", "Return", "CAN"):
                group, _, _, mates = ports[leg+role]
                pieces = []
                dia = CAN_OD if wire == "CAN" else POWER_OD
                a = release.copy()
                if role == "Roll":
                    # The installed part packs the two power cores into a
                    # single fixed run. Its break-out to separate pins
                    # starts inside the individual terminal keep-in.
                    a[0] += {"Positive": -1.17, "Return": 1.17, "CAN": 3.77}[wire]
                else:
                    bow = bows[leg+"Roll"+(role+wire if wire != "CAN" else wire)]
                    if wire != "CAN":
                        pieces.append(straight("RaceTail"+leg+role+wire,leg,"rollfixed",dia,
                                               a,bow.arcs[0].start))
                    a = bow.arcs[-1].end
                if role == "Knee":
                    pitch = bows[leg+"Pitch"+(role+wire if wire != "CAN" else wire)]
                    if wire != "CAN":
                        tag = "CarrierTail"+leg+wire
                        b = pitch.arcs[0].start
                        if leg.startswith("R"):
                            pieces.append(rear_bridge(tag,leg,dia,a,b))
                        else:
                            pieces.append(straight(tag,leg,"carrier",dia,a,b))
                    a = pitch.arcs[-1].end
                mate = knee_port(mates, a)
                ix = next(i for i,m in enumerate(mates) if m is mate)
                tail = record_tail(role,leg,wire,a,ix,group,dia)
                tails.extend(pieces)
                if wire == "CAN" and role in ("Roll", "Hip"):
                    if role == "Roll":
                        output = bows[leg+"RollCAN"].arcs[0].start
                    else:
                        output = bows[leg+"PitchCAN"].arcs[0].start
                    record_tail(role,leg,wire,output,1-ix,group,dia,"Out")
                if wire != "CAN" and tail:
                    debt = [] if role == "Roll" else [bow]
                    if role == "Knee":
                        debt.append(pitch)
                    lengths[leg+role+wire] = 14.+run.length-trimmed+sum(v.length for v in pieces+debt)+tail.length+MATE_DEPTH
    return tails, lengths, unresolved, crossing_factory
