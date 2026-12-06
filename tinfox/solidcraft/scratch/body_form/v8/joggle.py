"""Pan tab joggle angle from the constraints (rear tab, written in the +X frame):
  rise H = foot underside - pan underside = -49.175 - -62.97 (tab land under the foot, pan flat on the ground line)
  land: the underside flat must start at X_L <= 125.3 - 3.5 (M4 ISO 4762 head radius) - 0.3 = 121.5
  bends: 5052-H32 1/8 in, inside radius R = 1t, outside 2t
  clearance >= 2 mm to the turned breakout's fuse holders F_X30_6/3 (X <= 110.23, Z >= -55.95 in this frame)
The clearance grows monotonically with the angle (the ramp leaves the fuse corner), so the smallest angle that gives
2 mm is found by bisection; the straight ramp between the two bends is reported for forming."""
import math, numpy as np
import sys
t = 3.175; R = t; Z0 = -62.97; Z1 = -49.175; H = Z1 - Z0; XL = float(sys.argv[1]) if len(sys.argv) > 1 else 121.5; FX, FZ = 110.23, -55.95
def top(th):
    # underside corners: lower (XB, Z0), upper (XT, Z1); upper bend inside tangent on the land = XT + R tan(th/2) = XL
    XT = XL - R * math.tan(th / 2); XB = XT - H / math.tan(th)
    u = np.array([math.cos(th), math.sin(th)]); n = np.array([-math.sin(th), math.cos(th)])
    # top surface: flat Z0+t, then concave R about the lower bend (inside of that bend is the top), then the ramp line, then convex 2t at the upper bend
    lower_top_corner = np.array([XB, Z0]) + n * t + u * (t * math.tan(th / 2) - t / math.tan(th) * 0) if False else None
    # sample the true top surface: offset the underside polyline by t with the bend arcs
    P = []
    c1 = np.array([XB - (R + t) * math.tan(th / 2) * 0, 0])     # placeholder (computed below)
    # lower bend: underside is outside (radius R + t) centred at C1 above the underside
    C1 = np.array([XB - (R + t) * math.tan(th / 2), Z0 + R + t])
    for a in np.linspace(-math.pi / 2, -math.pi / 2 + th, 60): P.append(C1 + R * np.array([math.cos(a), math.sin(a)]))
    # upper bend: underside inside radius R centred at C2 below the land underside; top surface radius R + t
    C2 = np.array([XL, Z1 - R])
    for a in np.linspace(math.pi / 2 + th, math.pi / 2, 60)[::-1][::-1]: P.append(C2 + (R + t) * np.array([math.cos(a), math.sin(a)]))
    P = np.array(P)
    seg = np.vstack([[[FX - 20, Z0 + t]], P, [[140, Z1 + t]]])
    # min distance from the fuse corner region (box X <= FX, Z >= FZ) to the top-surface polyline
    S = np.vstack([np.linspace(seg[i], seg[i + 1], 40) for i in range(len(seg) - 1)])
    dx = np.maximum(S[:, 0] - FX, 0); dz = np.maximum(FZ - S[:, 1], 0); inside = (S[:, 0] <= FX) & (S[:, 1] >= FZ)
    d = np.where(inside, -1, np.hypot(dx, dz)).min()
    straight = H / math.sin(th) - (R + t) * math.tan(th / 2) - R * math.tan(th / 2) - t * 0
    return d, XB, XT, C1, straight
lo, hi = math.radians(45), math.radians(89.9)
for _ in range(50):
    m = (lo + hi) / 2
    if top(m)[0] >= 2.0: hi = m
    else: lo = m
for th in (45, math.degrees(hi)):
    d, XB, XT, C1, s = top(math.radians(th))
    print(f'theta {th:.1f}: clearance {d:.2f}, underside corners XB {XB:.2f} XT {XT:.2f}, ramp straight {s:.1f}, flat land {XL}..132.45')
for th in (60, 63, 65, 67, 90):
    d, XB, XT, C1, s = top(math.radians(min(th, 89.9)))
    print(f'theta {th}: clearance {d:.2f}, XB {XB:.2f}, XT {XT:.2f}, ramp straight {s:.1f}')

d, XB, XT, C1, s_ = top(math.radians(45))
land = 145.45 - XL
print(f'XL {XL}: 45 deg clearance {d:.2f}, ramp straight {s_:.1f}, land flat {land:.2f}, lower bend tangent X {XB - (R + t) * math.tan(math.radians(22.5)):.2f}')
