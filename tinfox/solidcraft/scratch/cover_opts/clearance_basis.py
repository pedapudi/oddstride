"""Closed-form fuse bounds and V1 cable centreline estimates in body coordinates."""
from math import dist, sqrt

FUSE_TOP = 146.125
OUTER_CLEARANCE = 4.0  # The 3 mm shell and 1 mm required inside clearance.
STRETCH, ROUND = 2.2, 20.0
MAJOR = STRETCH * (2200 - 820)


def crown_height(x, y, inward=0):
    """Base-Z crown or centre of a rolling ball on its inward parallel."""
    minor = STRETCH * 820 - inward
    radial = MAJOR + sqrt(minor**2 - y**2)
    return 113 + STRETCH * (sqrt(radial**2 - (x - 32)**2) - STRETCH * 2200)


def upright_fuse_bound(x, y, ball_x):
    """Sufficient H for a 4 mm sphere inside the stretched rolling ball.

    Let E be the diagonal quadratic form of the ball stretched to an ellipsoid.
    For a fuse offset q from its centre, (q+d)'E(q+d) <=
    q'Eq + 8*|Eq| + 16/R^2 for all |d| <= 4. Set that bound to 1.
    """
    height = STRETCH * ROUND
    dx = x - ball_x
    limit = 1 - (dx**2 + OUTER_CLEARANCE**2) / ROUND**2
    linear = 2 * limit + (2 * OUTER_CLEARANCE / height)**2
    constant = limit**2 - (2 * OUTER_CLEARANCE * dx / ROUND**2)**2
    z_sq = 2 * constant / (linear + sqrt(linear**2 - 4 * constant))
    return FUSE_TOP - crown_height(ball_x, y, inward=ROUND) - height * sqrt(z_sq)


# Longitudinal extremes of the top corners of the rotated keep-outs, with
# the larger absolute Y per end. The V1 4 mm sphere fits under the unrounded
# crown once the crown at its outward XY extent clears its top.
for x, y, outward in [(90.1, 22.5, 1), (-123.1, 22.5, -1)]:
    roof = crown_height(x + outward * OUTER_CLEARANCE, y + OUTER_CLEARANCE)
    print(f"V1 fuse at X={x:g}: sufficient H {FUSE_TOP + OUTER_CLEARANCE - roof:.3f}")
for x, y, cx in [(110.2, 22.5, 96.5), (-143.2, 22.5, -132)]:
    print(f"V2 fuse at X={x:g}: sufficient H {upright_fuse_bound(x, y, cx):.3f}")

# Lug positions have the 10 mm standoff above the 1.6 mm PCB.
# Core XY comes from layout/pdn/place_pdn.py, transformed from board axes.
# Route centres exit upward in the outboard link strip, run above the boards,
# then descend outside the -Y PCB edge and turn in toward the core's lugs.
core = [(99 - y, 65 - 118.5, 94.025) for y in (15, 38, 61)]
for name, x, ys, upper in [
    ("front", 99.9, (23, 0, -23), [(96, -16, 164), (65, -48, 164)]),
    ("rear", -132.9, (-23, 0, 23), [(-119, -15, 164), (26, -15, 164), (59, -48, 164)]),
]:
    lengths = []
    for y, terminal in zip(ys, core):
        route = [(x, y, 137.125), (x, y, 154), *upper,
                 (61, -77, 147), (61, -77, 112), (terminal[0], -76, 101), terminal]
        lengths.append(sum(dist(a, b) for a, b in zip(route, route[1:])))
    print(f"V1 {name} link (plus, ground, ground 2), mm: {[round(n, 1) for n in lengths]}")
