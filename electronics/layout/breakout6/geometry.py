"""Six-outlet breakout (D77, fitted twice) geometry: one outlet cell repeated six times (all mm, KiCad axes: x east, y south).

Owner, 2026-12-06: "can the fuse be located above the xt30 connector with the LED next to the fuse in a way that the
fuse holder doesn't block the LED? can you make that a consistent pattern across the whole PCB?"

The cell is written in the north frame: dx from the column centre c, y from the north frame line (y 0). The three
north cells use it as written; each south cell is the same cell turned 180 degrees about (c, H/2). Every number
below comes from a footprint dimension or a clearance rule, named beside it.
"""
import math

H = 69.0
EDGE = 1.0                        # N and S board edges sit 1.0 mm in from the y 0 / H frame: 0.5 mm behind each XT30 mating face
NCOL = 3
C0, PITCH = 32.08, 23.5           # plug columns (unchanged): column 0 S plug courtyard starts at x 20.16, beside the link strip
COLS = [round(C0 + PITCH * j, 3) for j in range(NCOL)]
PIN_N, PIN_S = 12.23, 56.77       # plug pin rows (unchanged): mating face 0.5 mm beyond the edge
STRIP = 20.1                      # link strip (cable only, D77): link pad x 12.6 + 7.5 mm keep-free
LINK = {'P_IN_MINUS_2': (12.6, 11.5), 'P_IN_MINUS': (12.6, 34.5), 'P_IN_PLUS': (12.6, 57.5)}

# Footprint dimensions used by the cell (from the library footprints on the board).
PLUG_CRT = 14.175                 # XT30PW(2+2) courtyard, inboard edge of a north plug (pin row 12.23 + 1.945)
CLIP_DX = 6.75                    # clip holes 13.5 mm apart, fuse centred
CLIP_ROW = 1.7                    # each clip has two holes 1.7 mm either side of the fuse line
CLIP_CRT_OUT, CLIP_CRT_LANE, CLIP_CRT_BACK = 4.495, 7.595, 3.095   # clip courtyard: plug side, lane side, closed back
CLIP_KEEP = 1.4 + 3.0             # clip pad radius + 3 mm to other metal (soldering, fuse insertion)
LED_CRT = (0.995, 1.725)          # 0805 LED courtyard half-sizes (across, along), standing in y
LED_PAD = (0.7, 0.4875, 0.9375)   # 0805 pad half-width across, half-length along, pad centre offset
CAP_R = 3.444                     # 6.3 mm radial courtyard radius (C_OUT, C_BRK_BULK_2)
BULK_R = 6.544                    # 12.5 mm radial courtyard radius (C_BRK_BULK)
HOLE_R = 3.4925                   # M3 hole courtyard radius
HOLE_KEEP = 4.6                   # 1.6 mm hole radius plus 3.0 mm of clearance to routed copper

# Fuse row: as close to the plug as the courtyards allow, so the fuse sits directly above its plug.
YF = round(PLUG_CRT + CLIP_CRT_OUT + 0.03, 2)            # 18.70; the clip courtyard meets the plug courtyard
LANE = YF + CLIP_CRT_LANE                                 # 26.295: bottom of the 5 mm lane on the inboard side of the fuse
MID = H / 2                                               # 34.5: N and S cells meet here

# LED: standing at the outlet end of the fuse, outside the 19.1 mm fuse length (shadow-free from above and from the
# plug side), just past the outlet clip's closed back, and with its pads 3 mm from the clip pads.
LED_DX = round(CLIP_DX + CLIP_CRT_BACK + LED_CRT[0] + 0.01, 2)                       # 10.85
_dx = LED_DX - LED_PAD[0] - CLIP_DX
LED_Y = math.ceil((YF + CLIP_ROW + math.sqrt(CLIP_KEEP ** 2 - _dx ** 2) + LED_PAD[1] + LED_PAD[2]) * 20) / 20   # 24.65

# Board width and holes. Holes H1/H2 stay in the link strip at the west end; the pattern is 180-degree symmetric about
# the board centre so one design fits front and rear. The east holes are the mirrors of H1/H2 and must clear the
# column 2 outlet clip courtyard, which sets the width; H1/H2 move 0.2 mm west (washer radius 3.5 mm to the edge).
HOLE_EDGE = 3.5
W = round(COLS[-1] + CLIP_DX + CLIP_CRT_BACK + HOLE_R + 0.03 + HOLE_EDGE, 2)       # 95.95 (was 91.0)
# The two inner holes sit on the centre line in the middles of columns 0 and 1, symmetric about W/2.
HOLE_DX = round((W - COLS[0] - COLS[1]) / 2, 3)                                       # 4.145
HOLES = [(HOLE_EDGE, 18.0), (HOLE_EDGE, 51.0), (W - HOLE_EDGE, 18.0), (W - HOLE_EDGE, 51.0),
         (COLS[0] + HOLE_DX, MID), (COLS[1] + HOLE_DX, MID)]
# Outline corner radii by corner (KiCad axes: top is the north edge). For handling (no sharp corner against hands or cable
# insulation) and the fit inside the rounded body. 3 mm on all four: the nearest copper, a via 6.4 mm from the SW corner,
# and the corner plugs' courtyards (5.0 mm) allow more (layout/round_corners.py measures the limits).
CORNER_R = {'top_left': 3.0, 'top_right': 3.0, 'bottom_left': 3.0, 'bottom_right': 3.0}

# C_OUT: below the lane on the outlet side, clear of the LED, and clear of the inner hole at (HOLE_DX, MID).
COUT_Y = 29.80                                            # LED courtyard bottom 26.375 + 3.40 (circle to corner)
COUT_DX = round(HOLE_DX + math.sqrt((CAP_R + HOLE_R + 0.05) ** 2 - (MID - COUT_Y) ** 2), 2)   # 9.25..9.3
# Indicator diode and resistor: under the rail clip, below the lane, clear of the previous column's C_OUT, of the
# inner-hole image at (-HOLE_DX, MID) and of the C_BRK_BULK slot (radius BULK_R at (0, MID)). Horizontal, D above R.
D_DX, D_Y = -7.0, 27.55          # SOD-123: K east (FLED), A west (outlet)
R_DX, R_Y = -8.18, 30.00         # 1206: pad 2 east (FLED), pad 1 west (VBUS_MOTOR)

# Column-level parts in the column middles on the centre line (free in every cell).
BULK = (COLS[2], MID)            # C_BRK_BULK 220 uF, column 2 middle (body centre)
BULK2 = (COLS[0] - 2.9, MID)     # C_BRK_BULK_2 22 uF, column 0 middle west of H_BRK_5 (body centre)
WARN_N_COL, WARN_S_COL = 0, 0     # the POWER PINS ONLY legends stay in the link strip


def cell(c, south):
    """Map an N-frame point (dx, y) of the cell in column c to the board (S: 180 degrees about (c, MID))."""
    if not south:
        return lambda dx, y: (c + dx, y)
    return lambda dx, y: (c - dx, H - y)


def outlets():
    """k -> dict(col, edge, c, plug (x,y,rot), fuse (x,y,rot)). N plugs k 1..3, S plugs k 4..6, W to E."""
    out = {}
    for j, c in enumerate(COLS):
        out[j + 1] = dict(col=j, edge='N', c=c, plug=(c, PIN_N, 180), fuse=(c, YF, 0))
        out[j + 1 + NCOL] = dict(col=j, edge='S', c=c, plug=(c, PIN_S, 0), fuse=(c, H - YF, 180))
    return out


def clip_xy(fuse, side):
    """Clip L (side -1, rail, _1) or R (side +1, outlet, _2) centre for a fuse (x, y, rot)."""
    x, y, r = fuse
    s = side if r == 0 else -side
    return (x + s * CLIP_DX, y)
