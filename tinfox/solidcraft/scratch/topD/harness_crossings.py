"""Inextensible cable paths at the original roll and hip pitch bearings."""
from dataclasses import dataclass
import math

import numpy as np
from scipy.optimize import brentq

from study import cmd, paint
from working_harness import LEGS, PALETTE

ROLL_LIMIT = 62
ARC_ALLOWANCE = 8
# Two separately fused circuits cross roll. Only the knee circuit crosses
# pitch, with a daisy-chain signal pair at each joint.
POWER_OD = 2.34
PAIR_OD = 2.60
POWER_RETURN = 36.0
PAIR_RETURN = 40.0
PITCH_LIMITS = ((-85., 80.), (16.052, 149.))


@dataclass(frozen=True)
class Arc:
    start: np.ndarray
    center: np.ndarray
    end: np.ndarray
    halfway: np.ndarray
    radius: float
    angle: float

    def sample(self, steps):
        u = (self.start - self.center) / self.radius
        m = (self.halfway - self.center) / self.radius
        h = self.angle / 2
        v = (m - u * math.cos(h)) / math.sin(h)
        t = np.linspace(0, self.angle, steps + 1)[:, None]
        return self.center + self.radius * (u * np.cos(t) + v * np.sin(t))

    def transformed(self, t):
        p = lambda v: t[:3, :3] @ v + t[:3, 3]
        return Arc(p(self.start), p(self.center), p(self.end),
                   p(self.halfway), self.radius, self.angle)


@dataclass(frozen=True)
class Crossing:
    name: str
    leg: str
    joint: str
    diameter: float
    arcs: tuple

    @property
    def length(self):
        return sum(a.radius * a.angle for a in self.arcs)

    def commands(self):
        path = "Path" + self.name
        p = [cmd("sketch.create3d", name=path)]
        for a in self.arcs:
            p.append(cmd("sketch.arc3d", start=a.start.tolist(),
                         through=a.halfway.tolist(), end=a.end.tolist()))
        return p + [cmd("sketch.finish"),
                    cmd("solid.pipe", path_sketch=path,
                        path=[f"w{i+1}" for i in range(len(self.arcs))],
                        diameter=self.diameter, body_name=self.name)] + paint(self.name, PALETTE[self.leg], "PLA")


def roll_clock_axis(leg):
    sx, sy = LEGS[leg]
    return (np.array([0., sy * 68., 0.]), np.array([sx, 0., 0.]),
            np.array([0., sy, 0.]), np.array([0., 0., 1.]))


def pitch_clock_axis(leg):
    sx, sy = LEGS[leg]
    return (np.array([sx * 221.9, 0., 0.]), np.array([0., sy, 0.]),
            np.array([1., 0., 0.]), np.array([0., 0., -1.]))


def axial_fold(axis, axle, r, e, phase, angle, window):
    """Wrap two equal-radius tracks joined by a translating 180° return.

    For deflection q the individual wraps are c+q/2 and c-q/2.
    Their sum stays fixed. The tangent return has curvature 1/e and
    translates around the drum without pulling through either end clip.
    """
    top, axial, y, z = axis
    a = math.radians(phase)
    q = math.radians(angle)
    c = math.radians(window / 2 + ARC_ALLOWANCE)
    b = a + c + q / 2
    cp = top + axle * axial
    cq = cp + 2 * e * axial

    def norm(t):
        return y * math.cos(t) + z * math.sin(t)

    def wrap(center, p, u):
        return Arc(center + r * norm(p), center, center + r * norm(u),
                   center + r * norm((p + u) / 2), r, abs(p - u))

    leading = cp + r * norm(b)
    trailing = cq + r * norm(b)
    tangent = -y * math.sin(b) + z * math.cos(b)
    middle = (leading + trailing) / 2
    return (wrap(cp, a, b), Arc(leading, middle, trailing, middle + e * tangent, e, math.pi),
            wrap(cq, b, a + q))


def outward_bow(axis, first, span, r, phase, deflection, extreme):
    """Set the constant cable length from the required sagitta at full travel."""
    origin, ax, u, v = axis
    a, q, qmax = map(math.radians, (phase, deflection, extreme))
    norm = lambda t: u * math.cos(t) + v * math.sin(t)
    p = origin + first * ax + r * norm(a)
    z = origin + (first + span) * ax + r * norm(a + q)
    lift = r * (1 - math.cos(qmax / 2)) + 3.
    far_chord = math.hypot(span, 2 * r * math.sin(qmax / 2))
    far_radius = (far_chord ** 2 / 4 + lift ** 2) / (2 * lift)
    length = far_radius * 2 * math.asin(far_chord / (2 * far_radius))
    chord = float(np.linalg.norm(z - p))
    h = brentq(lambda w: math.sin(w) / w - chord / length, 1.e-6, math.pi - 1.e-6)
    radius = length / (2 * h)
    normal = norm(a + q / 2)
    middle = (p + z) / 2
    return (Arc(p, middle - radius * math.cos(h) * normal, z,
                middle + radius * (1 - math.cos(h)) * normal, radius, 2 * h),)


def crossings(kin, q, deltas, use_bow=True, side_land=True):
    for leg, values in q.items():
        sx, sy = LEGS[leg]
        roll = values[0] * sy
        for i, n in enumerate(("HipPositive", "HipReturn", "KneePositive", "KneeReturn", "CAN")):
            data = n == "CAN"
            edge = PAIR_RETURN if data else POWER_RETURN
            axis = roll_clock_axis(leg)
            if use_bow and side_land:
                # Keep every moving anchor on the first plane just
                # beyond the retainer. Stack the lanes radially instead
                # of stepping the last ones into the knee motor in X.
                rad = 53.5 + 4.8 * i
                span = 82 + rad - 53.5
                # The rear outboard floor clears the lower quarter.
                # At the front the working-pose thigh clears the upper
                # quarter. Keep the front full-roll tuck as a separate
                # limit case in the clearance report.
                # A 1.1° increase on the front hip return advances that
                # lane 1.12 mm along the near-normal to the curb-pose
                # thigh. The guide separation from adjacent lanes stays
                # above the 4.8 mm radial pitch.
                clock = 41.1 if sx > 0 and n == "HipReturn" else 40. if sx > 0 else -40.
                arcs = outward_bow(axis, 176.25 - span, span, rad, clock, roll, ROLL_LIMIT)
            elif use_bow:
                # R49.25 skin sets the outboard R53 anchors. The 78 mm
                # span connects the motor-back to the retainer-outboard land.
                arcs = outward_bow(axis, 98 + 3.2 * i, 78., 53., 0., roll, ROLL_LIMIT)
            else:
                axle = 145.45 + 2.05 + 3.2 * i
                arcs = axial_fold(axis, axle, 48., edge, -35., roll, ROLL_LIMIT)
            yield Crossing(leg + "Roll" + n, leg, "roll", PAIR_OD if data else POWER_OD, arcs)
        # Locate pitch take-up outside the 44 mm carrier and knee-can
        # rim. The three lanes start at the carrier's rear cup opening.
        # Centre the arc inventory over this end's actual pitch travel.
        lo, hi = PITCH_LIMITS[sx < 0]
        axis = kin.J[leg + "_hip"]
        neutral = (lo + hi) / 2
        # Right-hand rotation about the installed pitch vector moves
        # the local radial axis toward -Z for the front pair.
        sense = np.sign(axis["z"][1]) * (1. if side_land else sx)
        theta = (values[1] - neutral) * sense
        for i, n in enumerate(("KneePositive", "KneeReturn", "CAN")):
            data = n == "CAN"
            axle = 23.5 + 3.2 * i
            phase = (neutral - kin.saved[leg + "_hip"]) * sense - 42.
            if use_bow:
                # Both thighs fold aft. On the rear pair the diagonal
                # clears the end-frame face ahead of the moving clip.
                rear = side_land and sx < 0
                phase = -75. if rear else 0.
                if rear:
                    # Use the outside of the moving flange. At the
                    # bow's centre Y exceeds the roll-barrel radial
                    # limit even when the bow points forward.
                    axle = 78.5 + 3.2 * i
                arcs = outward_bow(pitch_clock_axis(leg), axle, 75. if rear else 90., 51., phase,
                                   theta, (hi - lo) / 2)
            else:
                arcs = axial_fold(pitch_clock_axis(leg), axle, 49.,
                                  PAIR_RETURN if data else POWER_RETURN, phase,
                                  theta, (hi - lo) / 2)
            yield Crossing(leg + "Pitch" + n, leg, "pitch", PAIR_OD if data else POWER_OD,
                           tuple(a.transformed(deltas[axis["a"]]) for a in arcs))
