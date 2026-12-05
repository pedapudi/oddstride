"""Breakout board geometry shared by the placement and copper scripts (all mm, KiCad axes: x east, y south)."""
W, H = 163.0, 69.0
STRIP = 23.0                      # overlap strip under the core, x 0..23
C0, PITCH = 33.58, 23.5           # plug column centres; the E plug courtyard ends at x 163
COLS = [round(C0 + PITCH * j, 3) for j in range(6)]
PIN_N, PIN_S = 12.23, 56.77       # plug pin rows: mating face 0.5 mm inside the edge, courtyard on the edge
YN, YS = 26.95, 42.05             # standard columns: N fuse (rot 0) and S fuse (rot 180), 15.1 mm apart
YN0, YS0 = 19.15, 34.25           # column 0: both fuses rot 0, 15.1 mm apart, cap to the S
CAP = (29.5, 48.30)               # C_BRK_BULK body centre (pad 1 at x - 2.5)
LINK = {'P_IN_MINUS_2': (11.5, 11.5), 'P_IN_MINUS': (11.5, 34.5), 'P_IN_PLUS': (11.5, 57.5)}
HOLES = [(COLS[1] - 8.2, 18.0), (COLS[2] - 8.2, 18.0), (COLS[4] - 8.2, 18.0), (COLS[5] - 8.2, 18.0),
         (43.2, 50.9), (COLS[2] + 8.2, 51.0), (COLS[3] + 8.2, 51.0), (COLS[4] + 8.2, 51.0), (COLS[5] + 8.2, 51.0)]
WARN_N_COL, WARN_S_COL = 3, 1     # columns whose band carries the edge warning (no hole there)
GAP_X = (COLS[0] + COLS[1]) / 2   # column 0/1 boundary, x 45.33: the column 0 indicator parts


def outlets():
    """k -> dict(col, edge, plug (x,y,rot), fuse (x,y,rot)). N plugs k 1..6, S plugs k 7..12, W to E."""
    out = {}
    for j, c in enumerate(COLS):
        out[j + 1] = dict(col=j, edge='N', c=c, plug=(c, PIN_N, 180), fuse=(c, YN0 if j == 0 else YN, 0))
        out[j + 7] = dict(col=j, edge='S', c=c, plug=(c, PIN_S, 0), fuse=(c, YS0, 0) if j == 0 else (c, YS, 180))
    return out


def clip_xy(fuse, side):
    """Clip L (side -1, rail, _1) or R (side +1, outlet, _2) centre for a fuse (x, y, rot)."""
    x, y, r = fuse
    s = side if r == 0 else -side
    return (x + s * 6.75, y)
