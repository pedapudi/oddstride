"""Rear roll crossing: rolling Z-fold about the roll axis (developed on the cylinder R).
Fixed lane at s_F (body), moving lane at s_M (carrier), both on radius R, clip at alpha A, lanes run toward
alpha A + G*... (G = -1: downward from the clip at the top-outboard). Two developed quarter turns and an axial
run at alpha b = A + G*C + delta/2 keep the length constant: lane F = R|b-A| - rho, lane M = R|b-A-delta| - rho.
C = (rho + land)/R + delta_max/2 keeps both lanes >= land at the extremes. delta = sy*roll (alpha convention of
harness_crossings.roll_clock_axis: alpha from outboard toward +Z).
Placement from rollfeas.py (free in every frame over all 701 configurations): the outboard gap between the
housing (r <= 43.5) and r ~78, s 100..174, alpha -20..64; nothing else around the rear housing is free in the
body frame, the carrier frame and against the tucked thigh at the same time."""
import math, numpy as np
import route
from datum import *
from harness_crossings import roll_clock_axis
from segment_model import Segment, ROLL_CORES, diameter, TangentTurn, DevelopedLine
from dataclasses import replace
from segment_check import station_samples

D_R = diameter(ROLL_CORES)            # 7.22
# R and S_M: the moving lane must stay beyond the pack and rear end frame when rolled +62 (pack s <= 163 at alpha >= 55,
# end frame s <= 176 at alpha >= 118): S_M = 170. The thigh fork envelope in the carrier frame there reaches r 62-64
# (rollspace_RL legC), so R - D/2 - 2.35 >= 64 -> R 70. (R 64 at S_M 162 hit the pack at +62 roll.)
R = 70.
S_M = 170.
A_F_DEG, A_M_DEG, G = 44., 44., -1   # clips below the pack edge (alpha 55 at r >= 55); riser arrives from above along the lane
LAND = 2.5
BEND = 13.35
RHO = BEND/math.sqrt(1-(BEND/R)**2) + .065
S_F = S_M - 30.   # axial run 2.8 mm between the two R13.6 developed turns
TRAVEL = 62.
C = (RHO + LAND)/R + math.radians(TRAVEL)/2 + abs(math.radians(A_F_DEG - A_M_DEG))/2   # each lane >= LAND at the extremes
REAR = ('RL', 'RR')

def cyl(leg):
    o, ax, u, v = roll_clock_axis(leg)
    return (o, ax, u, v, R)

def point(leg, s, a, r=R):
    o, ax, u, v = roll_clock_axis(leg)
    return o + s*ax + r*(math.cos(a)*u + math.sin(a)*v)

def tangent(leg, a):
    o, ax, u, v = roll_clock_axis(leg)
    return -math.sin(a)*u + math.cos(a)*v

def zfold(leg, delta):
    AF, AM = math.radians(A_F_DEG), math.radians(A_M_DEG)
    b = (AF + AM + delta)/2 + G*C
    eye = np.eye(4); c = cyl(leg)
    # developed coordinates (s, R*alpha); headings: 0 = +s, +pi/2 = +alpha
    h_out = G*math.pi/2                       # leaving the fixed clip toward b
    secs = (DevelopedLine(c, (S_F, R*AF), (S_F, R*b - G*RHO), eye),
            TangentTurn(c, (S_F, R*b - G*RHO), h_out, 0., RHO, eye),
            DevelopedLine(c, (S_F+RHO, R*b), (S_M-RHO, R*b), eye),
            TangentTurn(c, (S_M-RHO, R*b), 0., -h_out, RHO, eye),
            DevelopedLine(c, (S_M, R*b - G*RHO), (S_M, R*(AM+delta)), eye))
    return secs

def roll(leg, q):
    if leg not in REAR:
        return OLD_ROLL(leg, q)
    delta = LEGS[leg][1]*math.radians(q[0])
    return Segment(leg, 'RollFixed', 'RollMoving', ROLL_CORES, zfold(leg, delta), 'roll')

OLD_ROLL = route.roll

def ends(leg):
    """Fixed clip (cable arrives heading G*t into the lane) and moving clip (cable leaves heading -G*t), standing."""
    AF, AM = math.radians(A_F_DEG), math.radians(A_M_DEG)
    return point(leg, S_F, AF), G*tangent(leg, AF), point(leg, S_M, AM), -G*tangent(leg, AM)

def patch_static(runs):
    from port_routes import poly
    out = []
    for s in runs:
        if s.leg in REAR and s.start == 'Comb2' and s.end == 'RollFixed':
            rf, t_in, _, _ = ends(s.leg)
            pts = station_samples(s.sections)
            a = pts[0]
            sx, sy = LEGS[s.leg]
            rise = np.array([a[0], sy*(97.+1.5), 42.8-route.BUNDLE_R-.65])
            o, ax, u, v = roll_clock_axis(s.leg)
            depart = rise + ((S_F - 36.) - (rise-o)@ax)*ax
            path = (*poly([a, rise, depart], BEND/5), *route.tangent_link(depart, rf, ax, t_in, BEND))
            s = replace(s, sections=tuple(path))
        elif s.leg in REAR and s.start == 'RollMoving' and s.end == 'HipFanout':
            _, _, rm, t_out = ends(s.leg)
            p = station_samples(s.sections)
            s = replace(s, sections=tuple(route.tangent_link(rm, p[-1], t_out, unit(p[-1]-p[-2]), s.required_radius+.35)))
        out.append(s)
    return tuple(out)

def activate(loop):
    route.roll = roll
    base = loop.route_static_original if hasattr(loop, 'route_static_original') else loop.old_static
    loop.route_static_original = base
    from functools import lru_cache
    @lru_cache(None)
    def patched(kin, rev='anchors'):
        return patch_static(base(kin, rev))
    loop.old_static = patched
    base.cache_clear(); loop.static.cache_clear()
