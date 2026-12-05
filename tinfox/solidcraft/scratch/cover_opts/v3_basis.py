"""Body-frame stack and the boxed-clearance bounds for the inboard breakout placement."""
import math

SEAT = 52.425
APEX = 113
K, R, CX = 2.2, 20, 32
R_Y, R_X = K * 820, K * 2200
MAJOR = R_X - R_Y
SHELL_AND_GAP = 4
UPPER_BOTTOM = 125.525
THICKNESS, FUSE_HEIGHT = 1.6, 19
GAP = 1
POWER_SHIFT = -39.5
POWER_BOTTOM = 108.0


def crown(x, y):
    radial = MAJOR + math.sqrt(R_Y**2-y**2)
    return APEX + K*(math.sqrt(radial**2-(x-CX)**2)-R_X)


def front_ball(y):
    """The drafted end's inward parallel intersects the offset torus."""
    tc = K*math.tan(math.radians(1.5))
    sec = math.hypot(1, tc)
    torus_z = (APEX-SEAT)/K-R_X
    offset_radius = MAJOR + math.sqrt((R_Y-R)**2-y**2)
    distance = (116.5-R*sec-CX-tc*torus_z)/sec
    along = math.sqrt(offset_radius**2-distance**2)
    return CX+(distance-tc*along)/sec, SEAT+K*(torus_z+(tc*distance+along)/sec)


def front_pcb_height(seam):
    x, y = seam + GAP/2 + 91, 34.5
    center_x, center_z = front_ball(y)
    dx = x-center_x
    height = K*R
    # For |d|<=4, (q+d)'E(q+d) <= q'Eq + 8|Eq| + 16/R².
    # Solve the sufficient equality for (vertical offset / height)^2.
    limit = 1-(dx**2+SHELL_AND_GAP**2)/R**2
    linear = 2*limit+(2*SHELL_AND_GAP/height)**2
    constant = limit**2-(2*SHELL_AND_GAP*dx/R**2)**2
    if constant <= 0 or limit <= 0:
        return math.inf
    vertical_square = 2*constant/(linear+math.sqrt(linear**2-4*constant))
    return UPPER_BOTTOM+THICKNESS-center_z-height*math.sqrt(vertical_square)


def crown_clearance_height(x, y, top):
    """Sufficient H for a 4 mm sphere below the crown graph.

    Over the sphere's XY disk the far corner of its bounding square bounds
    both slope components. The cone with that slope bounds the roof from below.
    """
    dx, dy = abs(x-CX)+SHELL_AND_GAP, abs(y)+SHELL_AND_GAP
    cross = math.sqrt(R_Y**2-dy**2)
    radial = MAJOR+cross
    long = math.sqrt(radial**2-dx**2)
    slope = math.hypot(K*dx/long, K*radial*dy/(cross*long))
    return top+SHELL_AND_GAP*math.hypot(1,slope)-crown(x,y)


# The 8 mm of screw room beneath the rear link pads cannot overlap the
# brick, whose top is only 1.025 below the PCB. Its revised X starts at -57.55.
# With a 7.5 mm keep-free radius and 1 mm plan gap the link X is at most -66.05.
# The rear fuse lies under the crown and benefits from moving +X, so use
# that greatest permissible position. The front PCB and fuse bounds are lower.
POWER_BRICK_X0 = -18.05 + POWER_SHIFT
REAR_LINK_X = POWER_BRICK_X0-7.5-1
REAR_X0 = REAR_LINK_X-12.6
FRONT_X0 = REAR_X0+91+GAP
SEAM = FRONT_X0-GAP/2
FUSE_TOP = UPPER_BOTTOM+THICKNESS+FUSE_HEIGHT
FUSE_FRONT_H = crown_clearance_height(FRONT_X0+68.6, 22.5, FUSE_TOP)
FUSE_REAR_H = crown_clearance_height(REAR_X0+22.4, 22.5, FUSE_TOP)
H = math.ceil(100*max(front_pcb_height(SEAM), FUSE_FRONT_H, FUSE_REAR_H))/100


if __name__ == "__main__":
    print("V3 H and PCB X ranges", H, (FRONT_X0, FRONT_X0+91), (REAR_X0, REAR_X0+91))
    print("H bounds (front PCB, front fuse, rear fuse)", front_pcb_height(SEAM), FUSE_FRONT_H, FUSE_REAR_H)
    print("power capacitor H bound (revised base, shifted)",
          crown_clearance_height(-2.65,70.3,152.125),
          crown_clearance_height(-2.65+POWER_SHIFT,70.3,POWER_BOTTOM+1.6+25))

    # Even the unfilleted crown would require this minimum seam at H 40
    # with the rear fuse at its original, outboard end. The front fuse is
    # then too close to its rounded end, even in the broadest y=0 section.
    cap_h = 40
    required_z = FUSE_TOP+SHELL_AND_GAP-cap_h
    radial = MAJOR+math.sqrt(R_Y**2-22.5**2)
    rear_x = CX-math.sqrt(radial**2-(R_X+(required_z-APEX)/K)**2)
    stock_seam_min = rear_x+89.2
    front_ball_x, front_ball_z = front_ball(0)
    front_outer_x = front_ball_x+R*math.sqrt(1-((FUSE_TOP-cap_h-front_ball_z)/(K*R))**2)
    print("H40 stock fuse orientations: minimum seam X, resulting front fuse X, outer X",
          stock_seam_min, stock_seam_min+89.2, front_outer_x)
    print("Original lower drop: core aux fuse top and Z108.5 gap", 84.025+19, 108.5-84.025-19)
    print("Original footprint: local 19 mm brake fuse floor for the front PCB",
          84.025+19+20+1.6-SEAT+math.sqrt(1-(4-3/math.cos(math.radians(1.5)))**2))
