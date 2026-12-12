"""Rolling U-fold across each hip pitch joint, on the relieved carrier, fed from the hip fanout and
ending at the stock lower knee port. Geometry from the joint range and the bend rules only.

Cylinder about the pitch axis; angle alpha from the outboard-longitudinal direction (+X front, -X rear)
toward +Z; s = distance along the outboard pitch axis (= |body y|).
- Lane radius R = cup_r_out 44 + 2 mm moving rule + D/2 + 0.1 mm chord   (both lanes, equal radii:
  the fold length is then exactly constant).
- Thigh lane s 90 (outboard of the relief start 85 + 2 + D/2), carrier lane s 90 - 2E, feed lane s 90 - 4E;
  E = 13.35 is the flat U radius (>= 13.0 CAN rule).
- Thigh rotation theta (thigh point at alpha0 appears at alpha0 - theta) spans [tmin, tmax] over
  standing, both tucks and the 698 poses; the bight moves theta/2 (harness_crossings.axial_fold).
- Thigh anchor: tangent line from the R13.35 bend that leaves the lower knee plug (12.70 housing + 1.0).
- Carrier anchor alpha_C = alpha_T0 + (tmin + tmax)/2 so the fold is symmetric in its travel.
"""
import sys, math, os
sys.path.insert(0, 'build/chassis_d_upper_release')
import candidate, route
from datum import *
from harness_crossings import axial_fold, ARC_ALLOWANCE
from segment_model import Segment, PITCH_CORES, diameter, endpoints
from port_routes import poly
from segment_check import installed_segments, poses, station_samples
from scipy.optimize import brentq

D_P = diameter(PITCH_CORES)
R = 44. + 2. + D_P/2 + .35     # .35: checker chord .09 + tube tessellation .10 + mesh facet .16
E = 13.35
S_T = 90.
S_C = S_T - 2*E
S_F = S_C - 2*E + 2.0   # feed is knee power only (R11.7): U radius 12.4 keeps the feed 0.8 mm + D/2 off the upper hip plug's withdrawal box
PLUG = 12.70 + 1.0          # seated housing incl. terminals, then 1 mm of boot before the first bend
BEND = 13.35
LAND = 3.   # deg of lane kept at each clip at full travel (2.6 mm at R 49)

def frame(leg):
    sx, sy = LEGS[leg]
    return (np.array([sx*221.9, 0., 0.]), np.array([0., float(sy), 0.]),
            np.array([float(sx), 0., 0.]), np.array([0., 0., 1.]))

def point(leg, a, s, r=R):
    O, n, e1, e2 = frame(leg)
    return O + s*n + r*(math.cos(a)*e1 + math.sin(a)*e2)

def tangent(leg, a):
    O, n, e1, e2 = frame(leg)
    return -math.sin(a)*e1 + math.cos(a)*e2

def polar(leg, X):
    O, n, e1, e2 = frame(leg)
    d = X - O; s = d@n; d = d - s*n
    return math.atan2(d@e2, d@e1), s, math.hypot(d@e1, d@e2)

def theta(kin, leg, D):
    J = kin.J[leg+'_hip']; e1 = frame(leg)[2]; e2 = frame(leg)[3]
    Tc = D.get(J['a'], np.eye(4)); Tt = D.get(J['b'], np.eye(4))
    v = (Tc[:3, :3].T@Tt[:3, :3])@e1
    return -math.atan2(v@e2, v@e1)

@lru_cache(None)
def travel(kin):
    _, refs, _ = installed_segments()
    out = {}
    for leg in LEGS:
        t = [theta(kin, leg, kin.deltas(q)) for _, q in poses(kin, refs, True)]
        out[leg] = (min(t), max(t))
    return out

@lru_cache(None)
def plug(leg):
    p, m = stock_port(leg+'Knee', 'lower')
    off = (sum(p.powers)-4.85)/3
    end = p.mouth + off*p.tangent + PLUG*p.outward
    return p, m, end

@lru_cache(None)
def thigh_anchor(leg):
    """alpha_T0 where the R13.35 bend that leaves the plug radially lands on the tangent at the lane."""
    p, m, end = plug(leg)
    out = p.outward
    def corner(a):
        Q = point(leg, a, S_T); t = tangent(leg, a)
        # intersect line end + mu*out with Q - lam*t in the section plane
        A = np.array([out, t]).T
        mu, lam = np.linalg.lstsq(A, Q-end, rcond=None)[0][:2]
        V = end + mu*out
        turn = math.acos(np.clip(out@t, -1, 1))
        return V, mu, lam, BEND*math.tan(turn/2)
    def g(a):
        V, mu, lam, sb = corner(a)
        return mu - sb - .5
    a0 = polar(leg, end)[0]
    a = brentq(g, a0+.2, a0+math.radians(75))
    V, mu, lam, sb = corner(a)
    return a, V, lam, sb

@lru_cache(None)
def design(kin, leg):
    tmin, tmax = travel(kin)[leg]
    aT, V, lam, sb = thigh_anchor(leg)
    aC = aT - (tmin+tmax)/2
    window = math.degrees(tmax-tmin)/2
    return dict(aT=aT, aC=aC, q0=aT-aC, window=window, tmin=tmin, tmax=tmax, V=V, lam=lam, sb=sb)

def fold(kin, leg, D):
    d = design(kin, leg)
    th = theta(kin, leg, D)
    q = d['q0'] - th
    # Lane land kept at the clips at full travel: LAND deg instead of axial_fold's 8 deg, which brings the
    # bight 3 deg (2.6 mm) further from the roll bundle descending to the fanout (shortfall 1.0 mm at pose 476).
    curves = axial_fold(frame(leg), S_C, R, E, math.degrees(d['aC']), math.degrees(q), d['window'] - 2*(ARC_ALLOWANCE-LAND))
    T = D.get(kin.J[leg+'_hip']['a'], np.eye(4))
    place = lambda p: T[:3, :3]@p + T[:3, 3]
    moved = tuple(Arc(place(s.start), place(s.center), place(s.end), place(s.halfway), s.radius, s.angle)
                  for s in curves)
    return Segment(leg, 'PitchFixed', 'PitchMoving', PITCH_CORES, moved, 'pitch')

def transition(kin, leg):
    d = design(kin, leg)
    p, m, end = plug(leg)
    Q = point(leg, d['aT'], S_T); t = tangent(leg, d['aT'])
    lead = Q - 8.*t
    path = poly([Q, lead, d['V'], end], BEND/5)
    return Segment(leg, 'PitchMoving', 'KneeSideExit', PITCH_CORES, path, 'thigh', (m,))

def wrap(leg, a0, a1, s, r=R):
    O, n, e1, e2 = frame(leg)
    return Arc(point(leg, a0, s, r), O+s*n, point(leg, a1, s, r), point(leg, (a0+a1)/2, s, r), r, abs(a1-a0))

# Feed lane: carrier-fixed, snug on the cup (raceway, >= 0 to its own body) and radially under the
# lower-hip CAN, which crosses the same quadrant at r 52.7: R_F = cup_r_out + D/2 + .35.
R_F = 44. + D_P/2 + .35

def feed(kin, leg, arrival):
    """Carrier-fixed knee power only: hip fanout throat -> feed lane (s_F, R_F) toward -alpha -> fixed U ->
    carrier clip. The pair continues the arriving bundle's direction at the throat (no reversal) and
    separates from the hip tails inside the fanout collar."""
    from segment_model import PWR
    d = design(kin, leg)
    from distributor import throat
    th = throat(leg)
    a_th = polar(leg, th)[0]
    aC = d['aC']
    aF = a_th - math.radians(24.)
    C = point(leg, aF, S_F, R_F)
    link = route.tangent_link(th, C, arrival, -tangent(leg, aF), 11.85)
    lead = point(leg, aC, S_F, R_F); trail = point(leg, aC, S_C)
    mid = (lead+trail)/2; e = np.linalg.norm(trail-lead)/2
    U = Arc(lead, mid, trail, mid - e*tangent(leg, aC), e, math.pi)
    return Segment(leg, 'HipFanout', 'PitchFixed', PWR['Knee'], (*link, wrap(leg, aF, aC, S_F, R_F), U), 'carrier')

R_CAN = 44. + 1.3 + .35          # lower-hip CAN snug on the cup
def lower_can(kin, leg, old):
    """CAN from the lower hip port up the outer quadrant, then an axial S to the carrier clip, where it joins
    the knee power (it no longer climbs to the fanout and back). Developed turns sized for 13.0 in 3D."""
    from segment_model import TangentTurn, DevelopedLine
    d = design(kin, leg); aC = d['aC']
    O, n, e1, e2 = frame(leg)
    cyl = (O, n, e1, e2, R_CAN)
    r2d = 13.0/math.sqrt(1-(13.0/R_CAN)**2) + .2
    pts = station_samples(old.sections); P0 = pts[0]; d0 = unit(pts[1]-pts[0])
    s0 = polar(leg, P0)[1]
    a1 = polar(leg, P0)[0] + math.radians(22.)
    sC = S_C + 4.14 + .3
    a3 = aC - math.radians(1.5)                       # end beside the clip, inside its collar
    a2 = a3 - 2*r2d/R_CAN - math.radians(0)           # S starts here
    link = route.tangent_link(P0, point(leg, a1, s0, R_CAN), d0, tangent(leg, a1), 13.35)
    w = wrap(leg, a1, a2, s0, R_CAN)
    eye = np.eye(4)
    t1 = TangentTurn(cyl, (s0, R_CAN*a2), math.pi/2, 0., r2d, eye)
    line = DevelopedLine(cyl, (s0+r2d, R_CAN*a2+r2d), (sC-r2d, R_CAN*a2+r2d), eye)
    t2 = TangentTurn(cyl, (sC-r2d, R_CAN*a2+r2d), 0., math.pi/2, r2d, eye)
    return replace(old, end='PitchFixed', sections=(*link, w, t1, line, t2))

old_static = route.static

@lru_cache(None)
def static(kin, rev='anchors'):
    out = []
    runs = old_static(kin, rev)
    for s in runs:
        if s.start == 'PitchMoving' and s.end == 'KneeSideExit':
            continue
        if s.start == 'LowerHip':
            s = lower_can(kin, s.leg, s)
        out.append(s)
    for leg in LEGS:
        rm = next(s for s in runs if s.leg == leg and s.start == 'RollMoving' and s.end == 'HipFanout')
        pts = station_samples(rm.sections)
        arrival = unit(pts[-1]-pts[-2])
        out.append(feed(kin, leg, arrival))
        out.append(transition(kin, leg))
    return tuple(out)

def flex(kin, q, D, rev='anchors'):
    for leg in LEGS:
        yield route.roll(leg, q[leg])
        yield fold(kin, leg, D)

def knee_depth(leg, role, lower, revision=False):
    return PLUG if role == 'Knee' else route.earlier_depth(leg, role, lower, revision)

old_world = route.world

def world(kin, raw):
    import variants
    return variants.patch_world(old_world(kin, raw))

def activate():
    if os.environ.get('OPUS2_REAR'):
        import rear; rear.activate(sys.modules[__name__])
    route.world = world
    route.static = static
    route.flex = flex
    route.setup()
    route.motion_check.plug_depth = knee_depth
    # The occupied knee port is the stock lower port (route.setup's port() maps knee 'lower' to the upper port).
    old = route.motion_check.frontrear
    if not getattr(old, 'lower_knee', False):
        def frontrear(motor, which='lower', **kw):
            if motor.endswith('Knee') and which == 'lower':
                return stock_port(motor, 'lower', **kw)
            return old(motor, which, **kw)
        frontrear.lower_knee = True
        route.motion_check.frontrear = frontrear

def closure(kin):
    """Max distance between the fold's moving end and the thigh-fixed anchor over all poses."""
    _, refs, _ = installed_segments()
    worst = 0.
    for leg in LEGS:
        J = kin.J[leg+'_hip']
        Q = point(leg, design(kin, leg)['aT'], S_T)
        for lab, q in poses(kin, refs, True):
            D = kin.deltas(q)
            Tt = D.get(J['b'], np.eye(4))
            a, b = endpoints(fold(kin, leg, D).sections)
            worst = max(worst, np.linalg.norm(b - (Tt[:3, :3]@Q+Tt[:3, 3])))
    return worst

if __name__ == '__main__':
    import argparse, json
    activate()
    ap = argparse.ArgumentParser()
    ap.add_argument('check', choices=['info', 'clearance'])
    ap.add_argument('--range', type=int, nargs=2)
    ap.add_argument('--label', default='opus2')
    args = ap.parse_args()
    kin, refs, raw = installed_segments()
    if args.check == 'info':
        for leg in LEGS:
            d = design(kin, leg)
            print(leg, {k: (round(math.degrees(v), 2) if k in ('aT', 'aC', 'q0', 'tmin', 'tmax') else
                            (np.round(v, 2).tolist() if isinstance(v, np.ndarray) else round(v, 2)))
                        for k, v in d.items()})
        print('closure mm', closure(kin))
        q = {leg: (0., 30., -60.) for leg in LEGS}
        T = kin.deltas(q)
        for s in route.static(kin, 'anchors')+tuple(route.flex(kin, q, T)):
            if 'Pitch' in s.name or 'Knee' in s.name:
                a, b = endpoints(s.sections)
                print(f"{s.name:36s} {s.frame:9s} {np.round(a,1)} -> {np.round(b,1)} L={s.length:6.1f} R={s.radius:.2f}/{s.required_radius:.2f}")
        print({k: round(v, 1) for k, v in route.lengths(kin, 'anchors').items() if 'Knee' in k})
    else:
        limits = tuple(args.range) if args.range else None
        suffix = 'nominal' if not limits else '_'.join(map(str, limits))
        route.motion_check.check(args.label+'_'+suffix, limits, not limits, 'anchors', world_transform=world)
