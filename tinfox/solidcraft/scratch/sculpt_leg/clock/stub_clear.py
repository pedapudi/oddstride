#!/usr/bin/env python3
"""Clearance of radial cable stubs (D7, r 38 -> 60, at y 18.2 = middle of the RS02 connector blocks) leaving the
knee motor's two connectors, against the fixed roll retainer (x -55.45..-52.45, R 30..43 about X) and its nine M3
heads (D5.5, x -52.45..-49.45, r 36.5, at 0, 40, ... deg from +y toward +z), at the self-right poses.
Clocking phi: knee motor turned by +phi about leg +Y (= canonical +Z) from the assemble.py placement; connector
leg angles (from +x toward +z) are then -45-phi and 135-phi. Left leg (FL)."""
import math
HX0 = -76.45; RX0, RX1 = HX0 + 21, HX0 + 24; HEAD_X1 = HX0 + 27
POSES = [(r, h, k) for r in (44, -3) for (h, k) in ((60, -120), (80, -150), (-20, -154), (0, -90))]
def stub_pts(a_deg, y=18.2, r0=38.0, r1=60.0, n=45):
    a = math.radians(a_deg)
    return [((r0 + (r1 - r0) * i / (n - 1)) * math.cos(a), y, (r0 + (r1 - r0) * i / (n - 1)) * math.sin(a)) for i in range(n)]
def hip(p, h):
    h = math.radians(h); x, y, z = p
    return (x * math.cos(h) + z * math.sin(h), y, -x * math.sin(h) + z * math.cos(h))
def roll(p, r):
    r = math.radians(r); x, y, z = p
    return (x, y * math.cos(r) - z * math.sin(r), y * math.sin(r) + z * math.cos(r))
def d_annulus(p):   # distance from point to the retainer solid
    x, y, z = p; rho = math.hypot(y, z)
    dx = max(RX0 - x, 0, x - RX1); dr = max(30 - rho, 0, rho - 43)
    return math.hypot(dx, dr)
def d_heads(p):
    x, y, z = p; best = 1e9
    for k in range(9):
        t = math.radians(40 * k); cy, cz = 36.5 * math.cos(t), 36.5 * math.sin(t)
        dx = max(RX1 - x, 0, x - HEAD_X1); dr = max(math.hypot(y - cy, z - cz) - 2.75, 0)
        best = min(best, math.hypot(dx, dr))
    return best
def clearance(phi):
    worst = (1e9, None)
    for a0 in (-45, 135):
        a = a0 - phi
        for (r, h, k) in POSES:
            for p in stub_pts(a):
                q = roll(hip(p, h), r)
                d = min(d_annulus(q), d_heads(q)) - 3.5
                if d < worst[0]: worst = (d, (a0, (r, h, k)))
    return worst
if __name__ == "__main__":
    for phi in range(0, 360, 40):
        d, w = clearance(phi)
        print(f"phi {phi:3d}: connectors at leg {(-45-phi)%360:3d}, {(135-phi)%360:3d} deg; min clearance {d:6.2f} mm  (connector {w[0]}, pose roll/hip/knee {w[1]})")
