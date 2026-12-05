"""Six-outlet breakout (D77, fitted twice) geometry shared by the placement and copper scripts (all mm, KiCad axes: x east, y south)."""
W, H = 91.0, 69.0
EDGE = 1.0                        # N and S board edges sit 1.0 mm in from the y 0 / H frame: 0.5 mm behind each XT30 mating face (face at y 0.5 / H - 0.5), so no board lip lies under a plug nose
STRIP = 20.1                      # link strip (cable only, D77): link pad x 12.6 + 7.5 mm keep-free
NCOL = 3
DX = -1.50                        # shift of every column-0 feature from the 163 mm board
C0, PITCH = 32.08, 23.5           # column 0 S plug courtyard starts at x 20.16; the E plug courtyard ends at x 91.0
COLS = [round(C0 + PITCH * j, 3) for j in range(NCOL)]
PIN_N, PIN_S = 12.23, 56.77       # plug pin rows: mating face 0.5 mm inside the edge, courtyard on the edge
YN, YS = 26.95, 42.05             # standard columns: N fuse (rot 0) and S fuse (rot 180), 15.1 mm apart
YN0, YS0 = 19.15, 34.25           # column 0: both fuses rot 0, 15.1 mm apart, cap to the S
CAP = (29.5 + DX, 48.30)               # C_BRK_BULK body centre (pad 1 at x - 2.5)
LINK = {'P_IN_MINUS_2': (12.6, 11.5), 'P_IN_MINUS': (12.6, 34.5), 'P_IN_PLUS': (12.6, 57.5)}
# Four corner holes, 180-degree symmetric about the board centre (body request). The W pair sets the link pad x:
# 11.0 mm from (3.7, 18) and (3.7, 51) to the pads at x 12.6 (7.5 mm keep-free + 3.45 mm hole courtyard).
# Two more between the plug columns (the old N spot c1 - 8.2 and its mirror) put a hole within 25 mm of every plug.
HOLES = [(3.7, 18.0), (3.7, 51.0), (W - 3.7, 18.0), (W - 3.7, 51.0), (COLS[1] - 8.2, 18.0), (W - COLS[1] + 8.2, 51.0)]
HOLE_KEEP = 4.6                    # 1.6 mm hole radius plus 3.0 mm of clearance to routed copper
WARN_N_COL, WARN_S_COL = 1, 1     # column bands with no hole     # columns whose band carries the edge warning (no hole there)
GAP_X = (COLS[0] + COLS[1]) / 2   # column 0/1 boundary: the column 0 indicator parts
# Move the indicator rows out of H_BRK_5 and H_BRK_4, and clear the
# outlet 3 throat on the west side of H_BRK_3.
INDICATOR_SHIFT_X = {2: 0.95, 3: -1.40, 6: -0.95}


def outlets():
    """k -> dict(col, edge, plug (x,y,rot), fuse (x,y,rot)). N plugs k 1..3, S plugs k 4..6, W to E."""
    out = {}
    for j, c in enumerate(COLS):
        out[j + 1] = dict(col=j, edge='N', c=c, plug=(c, PIN_N, 180), fuse=(c, YN0 if j == 0 else YN, 0))
        out[j + 1 + NCOL] = dict(col=j, edge='S', c=c, plug=(c, PIN_S, 0), fuse=(c, YS0, 0) if j == 0 else (c, YS, 180))
    return out


def clip_xy(fuse, side):
    """Clip L (side -1, rail, _1) or R (side +1, outlet, _2) centre for a fuse (x, y, rot)."""
    x, y, r = fuse
    s = side if r == 0 else -side
    return (x + s * 6.75, y)
