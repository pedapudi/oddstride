"""Board 2 (computer power, 76 x 142 mm) copper: power pours, scripted escapes and lanes, then signal routing.

Layer plan: F parts, hot loops, short power; In1 and In4 ground planes only (PWR_GND W of the isolation strip, LOGIC_GND E);
In2 signals only (no pours); In3 power pours (+12V_SUP, +12V_LOGIC, +12V_USBC, VBAT_AUX, ISO_VINN); B power pours plus signals where free.
Local cluster geometry is the 115 x 90 attempt's, applied as rigid translations: `at(dx, dy)` shifts every zone box, track and via defined inside it.
usage: copper_pdn2.py [--seconds S]
"""
import sys, os, math, time, json, argparse, contextlib
import ctypes as ct
TOOLS = '/home/sunil/git/oddstride/electronics/tools'
sys.path.insert(0, TOOLS); os.chdir(TOOLS)
from pathlib import Path
from common import *
import route as R
from shapely.geometry import box, Point, Polygon, MultiPolygon, LineString
from shapely.ops import unary_union
from shapely.prepared import prep

ap = argparse.ArgumentParser(); ap.add_argument('--seconds', type=float, default=500)
ap.add_argument('--signal-mask', type=int, default=37)    # F, In2, B
A = ap.parse_args()
c = Contract(Path('../pdn2')); b = c.board()
for t in list(b.GetTracks()): b.RemoveNative(t)
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcb.F_SilkS and d.Type() == pcb.PCB_TEXT_T: b.RemoveNative(d)
for z in list(b.Zones()):
    if not z.GetIsRuleArea(): b.RemoveNative(z)

L, H = c.config['size_mm']
GX = 35.95
F, I1, I2, I3, I4, BC = 'F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu'
OFF = [0.0, 0.0]
@contextlib.contextmanager
def at(dx, dy):
    o = OFF[:]; OFF[0] += dx; OFF[1] += dy
    try: yield
    finally: OFF[:] = o
def U(*bs): return unary_union([box(q[0] + OFF[0], q[1] + OFF[1], q[2] + OFF[0], q[3] + OFF[1]) for q in bs])
def strip(pts, w): return unary_union([LineString([(x + OFF[0], y + OFF[1]) for x, y in pts]).buffer(w / 2, cap_style=2, join_style=2)])
class TL(list):
    def _t(self, t): return (t[0], t[1], t[2], (t[3][0] + OFF[0], t[3][1] + OFF[1]), (t[4][0] + OFF[0], t[4][1] + OFF[1]))
    def append(self, t): list.append(self, self._t(t))
    def extend(self, ts): [self.append(t) for t in ts]
    def __iadd__(self, ts): self.extend(ts); return self
class VL(list):
    def _t(self, v): return (v[0], v[1] + OFF[0], v[2] + OFF[1])
    def append(self, v): list.append(self, self._t(v))
    def extend(self, vs): [self.append(v) for v in vs]
    def __iadd__(self, vs): self.extend(vs); return self

# Domains: motor W of the isolation strip, logic E of it (the strip is a rule area on every layer)
MOTOR = U((0.5, 0.5, GX - 1.85, H - .5))
LOGIC = U((GX + 1.85, 0.5, L - .5, H - .5))
ZONES = []   # dict(net, layer, geom, prio, hard, target, name)
def Z(net, layer, geom, prio=10, hard=True, target=True, name=None):
    ZONES.append(dict(net=net, layer=layer, geom=geom, prio=prio, hard=hard, target=target, name=name or f'{net} {layer}'))
VIAS = VL(); TRACKS = TL(); FORCED = VL()
def gridf(net, xs, ys):
    for x in xs:
        for y in ys: FORCED.append((net, x, y))
def grid(net, xs, ys):
    for x in xs:
        for y in ys: VIAS.append((net, x, y))

# ---------------- ground planes (In1, In4 only; F and B soft fills for shielding and pad ties) ----------------
for L_ in (I1, I4):
    Z('PWR_GND', L_, MOTOR, 5, hard=False); Z('LOGIC_GND', L_, LOGIC, 5, hard=False)
for L_ in (F, BC):
    Z('PWR_GND', L_, MOTOR, 1, hard=False, target=False); Z('LOGIC_GND', L_, LOGIC, 1, hard=False, target=False)

# ---------------- motor side: J_LINK (x 0..22.3, pins 1,2,3,9,10 VBAT at y 40.7..32.3), cap, brick inputs, Q_BRICK ----------------
# VBAT_AUX: J_LINK pad band -> down to C_ISO12_IN pad 1 (6.95, 58.1) and E to brick pin 1 (32.25, 48.08); same outline on F, In3, B
VB = U((12.0, 30.0, 22.0, 43.0), (5.2, 43.0, 22.0, 59.6), (22.0, 45.2, 34.0, 51.0))
for L_ in (F, I3, BC): Z('VBAT_AUX', L_, VB, 20)
# ISO_VINN: brick pins 2,3 (x 32.25, y 55.7 and 63.32) to the Q_BRICK drain tab (24.35, 70.0)
IV = U((22.6, 53.4, 34.0, 74.6))
for L_ in (F, I3, BC): Z('ISO_VINN', L_, IV, 20)
# Q_BRICK source (pad 2, x 16.3) to the PWR_GND planes
Z('PWR_GND', F, U((9.8, 66.8, 16.7, 74.6)), 20)
gridf('PWR_GND', [11.0, 12.4, 13.8], [67.9, 69.5, 71.1, 72.7])
gridf('ISO_VINN', [23.4, 24.8], [66.4, 68.0, 69.6, 71.2, 72.8, 74.0]); gridf('ISO_VINN', [27.5, 28.9], [57.0, 58.5, 66.0, 67.5, 69.0, 70.5])
gridf('VBAT_AUX', [8.5, 10.0, 11.5], [46.0, 48.0, 50.0, 52.0]); gridf('VBAT_AUX', [24.0, 25.5, 27.0], [46.5, 48.0, 49.5])
TRACKS.append(('LINK_LOOP', F, .5, (14.44, 11.3), (19.94, 11.3)))          # LOOP pins 8 and 16, motor side
TRACKS.append(('AUX_EN', F, .2, (14.1, 65.8), (13.0, 65.8))); VIAS.append(('AUX_EN', 13.0, 65.8))
# isolator primary pins: stubs W to vias on the motor side
with at(GX - 24.5, 0):
    TRACKS += [('PDN_PRI_I2C_SDA', F, .2, (22.02, 4.04), (20.4, 4.04)), ('PDN_PRI_I2C_SCL', F, .2, (22.02, 2.77), (19.8, 2.77))]
    VIAS += [('PDN_PRI_I2C_SDA', 20.4, 4.04), ('PDN_PRI_I2C_SCL', 19.8, 2.77)]

# ---------------- brick output: +12V_SUP band, caps, In3 trunk to the fans ----------------
SUPF = U((80.8, 45.7, 86.2, 58.0), (86.2, 54.0, 114.0, 58.0), (94.6, 58.0, 98.4, 66.9), (104.0, 58.0, 107.8, 66.9), (88.4, 57.9, 89.7, 60.6), (93.1, 57.9, 94.4, 60.6))
Z('+12V_SUP', F, SUPF, 30)
SUP3 = U((80.8, 45.7, 86.2, 58.0), (86.2, 54.0, 114.0, 58.0), (94.6, 58.0, 98.4, 66.9), (104.0, 58.0, 107.8, 66.9), (110.0, 48.8, 114.0, 58.0))
for L_ in (I3, BC): Z('+12V_SUP', L_, SUP3, 30)
gridf('+12V_SUP', [87.0 + 2.4 * i for i in range(12)], [55.0, 56.8])
gridf('+12V_SUP', [95.5, 97.5], [60.0, 62.0, 64.0]); gridf('+12V_SUP', [104.9, 106.9], [60.0, 62.0, 64.0])
# In3 trunk to the two fan e-fuses (3.9 A each): N along x 86, W along y 12, then along y 6.9
Z('+12V_SUP', I3, strip([(86, 56), (86, 12), (73, 12), (73, 6.9), (63.4, 6.9)], 3.0).union(strip([(73, 6.9), (43.4, 6.9)], 3.0)).union(U((43.0, 6.9, 43.8, 11.8), (63.0, 6.9, 63.8, 11.8))), 28)

# ---------------- fan block (rigid shift of the old N block) ----------------
DXN = GX - 24.5
with at(DXN, 0):
    Z('FAN1_12V', F, U((32.0, 2.7, 33.8, 7.9), (32.25, 7.3, 36.0, 8.05), (32.25, 7.3, 32.65, 8.5)), 30)
    Z('FAN2_12V', F, U((50.7, 2.7, 52.5, 7.75), (50.7, 6.9, 56.7, 7.75), (52.25, 7.0, 52.65, 8.5), (54.7, 6.9, 56.7, 8.4)), 30)
    for x in (31.95, 51.95):   # e-fuse inputs drop to the In3 +12V_SUP trunk
        TRACKS.append(('+12V_SUP', F, .3, (x, 10.5), (x, 11.5))); VIAS.append(('+12V_SUP', x, 11.5))
    for dx in (0.0, 20.0):
        TRACKS += [('LOGIC_GND', F, .24, (31.3 + dx, 9.18), (30.75 + dx, 9.18)), ('LOGIC_GND', F, .24, (30.75 + dx, 9.18), (30.35 + dx, 9.7)),
                   ('LOGIC_GND', F, .24, (33.1 + dx, 9.62), (33.65 + dx, 9.62)), ('LOGIC_GND', F, .24, (33.65 + dx, 9.62), (34.0 + dx, 10.3)),
                   (f'FAN{1 if dx == 0 else 2}_ILM', F, .2, (33.1 + dx, 9.18), (33.6 + dx, 9.18)), (f'FAN{1 if dx == 0 else 2}_ILM', F, .2, (33.6 + dx, 9.18), (34.0 + dx, 9.0))]
        VIAS += [('LOGIC_GND', 30.35 + dx, 9.7), ('LOGIC_GND', 34.0 + dx, 10.3), (f'FAN{1 if dx == 0 else 2}_ILM', 34.0 + dx, 9.0)]
    # fan chip (0.4 mm pitch QFN): every signal pin has a scripted escape before any routing. Pad ends: W x 45.65, N y 15.65, E x 50.35.
    #  3V3 pins 1-3 and 25-27 strapped on the pad ends (ring), pin 5 own diagonal stub, pin 21 over the top to C_EMC2302_DEC,
    #  W/N signal pins to vias, E bus pins 17-20 on F.Cu and fanned out to vias or Q_FAN_T_*/Q_FAN_* gates, GND pins by the fan chip GND zone.
    N3 = 'PDN_ISO_3V3_IN'
    def P(n, pts, w=.2):
        for i in range(len(pts) - 1): TRACKS.append((n, F, w, pts[i], pts[i + 1]))
    P(N3, [(45.75, 16.8), (45.75, 17.55)])
    for x in (47.2, 47.6, 48.0): P(N3, [(x, 15.65), (x, 15.35)])
    P(N3, [(48.0, 15.35), (46.2, 15.35), (45.75, 15.8), (45.75, 16.8)])
    P(N3, [(50.35, 16.8), (50.6, 16.8), (50.6, 15.2), (52.98, 15.2), (52.98, 15.6)])
    VIAS.append((N3, 46.2, 15.35))                                           # ring root drops to the In2 3V3 trunk
    P(N3, [(45.65, 18.4), (45.15, 18.4), (44.65, 19.3)]); VIAS.append((N3, 44.65, 19.3))     # pin 5
    P('FAN2_TACH_IC', [(50.35, 18.4), (50.65, 18.4), (50.65, 19.9), (50.65, 20.2)]); VIAS.append(('FAN2_TACH_IC', 50.65, 20.2))
    P('FAN2_DRV', [(50.35, 18.0), (51.25, 18.0), (51.25, 18.75), (51.25, 19.05)]); VIAS.append(('FAN2_DRV', 51.25, 19.05))
    P('FAN1_TACH_IC', [(50.35, 17.6), (52.0, 17.6), (52.0, 19.95), (55.36, 19.95)])
    P('FAN1_DRV', [(50.35, 17.2), (52.4, 17.2), (52.4, 17.0)]); VIAS.append(('FAN1_DRV', 52.4, 17.0))
    P('PDN_ISOB_I2C_SCL', [(48.8, 15.65), (48.8, 14.3)]); VIAS.append(('PDN_ISOB_I2C_SCL', 48.8, 14.3))
    P('PDN_ISOB_I2C_SDA', [(49.2, 15.65), (49.2, 15.3), (49.6, 14.9), (49.75, 14.5)]); VIAS.append(('PDN_ISOB_I2C_SDA', 49.75, 14.5))
    P('PDN_ISOB_I2C_SDA', [(45.65, 18.0), (45.2, 18.0), (44.9, 17.7), (44.9, 17.4)]); VIAS.append(('PDN_ISOB_I2C_SDA', 44.9, 17.4))
    FORCED += [('LOGIC_GND', x, y) for x in (47.4, 48.6) for y in (17.4, 18.6)]
    Z('LOGIC_GND', F, U((46.7, 16.7, 49.3, 19.3), (45.65, 19.1, 46.7, 19.3), (49.3, 19.1, 50.35, 19.3), (46.7, 19.3, 46.9, 20.35),
                        (47.1, 19.3, 47.3, 20.35), (47.9, 19.3, 48.1, 20.35), (48.7, 19.3, 48.9, 20.35)), 36, name='fan chip GND')
# USB-C CC pull-up/CC-off resistors take +12V_USBC from the stage 2 In3 strip over one B.Cu run (microamps)
with at(DXN, -3.8):
    TRACKS += [('+12V_USBC', F, .3, (49.0, 39.33), (50.5, 39.33)), ('+12V_USBC', F, .3, (50.5, 39.33), (50.5, 40.6))]
    VIAS.append(('+12V_USBC', 50.5, 40.6))
TRACKS += [('+12V_USBC', BC, .3, (61.95, 36.8), (100.0, 36.8)), ('+12V_USBC', BC, .3, (100.0, 36.8), (113.7, 40.25))]   # ends on the stage 2 +12V_USBC via

# ---------------- USB-C PD stages and USB-C branch e-fuse: rigid shift (27, -2.5) ----------------
DXE = L - 115.0
STAGES = [(1, 79.5, 20.5, 16.5), (2, 79.5, 39.8, 34.5)]
def S(X, Y, *bs): return U(*[(X + a, Y + b_, X + c_, Y + d) for a, b_, c_, d in bs])
with at(DXE, -2.5):
    for k, X, Y, yc in STAGES:
        Z(f'PDN_PD{k}_SW1', F, S(X, Y, (-14.2, 0.5, -4.65, 7.7), (-4.65, 0.5, -2.65, 1.0), (-2.7, 0.5, -0.2, 0.9)), 40)
        Z(f'PDN_PD{k}_SW2', F, S(X, Y, (-14.2, -7.7, -4.65, -0.5), (-4.65, -1.0, -2.65, -0.5), (-2.7, -0.9, -0.2, -0.5)), 40)
        vin = S(X, Y, (0.15, 1.05, 2.8, 1.7), (2.7, 1.65, 6.75, 3.0), (4.4, 1.65, 6.75, 5.6), (6.6, 2.3, 9.0, 5.3))
        if k == 2: vin = vin.union(U((84.4, 45.0, 88.8, 48.0), (85.95, 47.5, 86.55, 48.7)))
        Z('+12V_USBC', F, vin, 40)
        Z(f'PDN_PD{k}_VOUT', F, S(X, Y, (0.15, -1.7, 2.8, -1.05), (2.7, -3.0, 6.75, -1.65), (4.4, -4.8, 12.2, -1.65), (10.4, -1.65, 12.2, -0.8),
                                 (12.2, -4.8, 16.4, -1.65), (14.0, -10.4, 16.4, -4.8), (16.4, -10.4, 18.3, -7.6)), 40)
        Z('LOGIC_GND', F, S(X, Y, (2.6, -1.55, 10.5, 2.25), (0.15, -0.3, 2.8, 0.3)), 35, name=f'PD{k} GND core')
        Z(f'PDN_PD{k}_VBUS', F, U((X + 22.1, Y - 8.3, X + 23.95, Y - 6.0), (X + 22.1, yc - 3.3, 106.3, yc - 2.1), (106.2, yc - 2.65, 107.8, yc - 2.15)), 40)
        Z(f'PDN_PD{k}_VBUS', F, U((104.4, yc + 2.05, 106.3, Y + 4.7), (X + 22.5, Y + 3.3, 106.3, Y + 4.7), (106.2, yc + 2.15, 107.8, yc + 2.65)), 40)
        Z(f'PDN_PD{k}_VBUS', BC, U((X + 22.1, Y - 8.3, 106.3, Y + 4.7)), 40)
    Z('+12V_USBC', I3, U((84.3, 22.7, 91.9, 48.0)), 40)
    for k, X, Y, yc in STAGES:
        grid('LOGIC_GND', [X + 7.6, X + 8.6, X + 9.6], [Y - 0.45]); grid('LOGIC_GND', [X + 9.6], [Y + 0.55, Y + 1.55])
        grid('LOGIC_GND', [X + 11.34], [Y - 10.2, Y - 7.9])
        grid('+12V_USBC', [X + 7.2, X + 8.2], [Y + 2.95]); VIAS.append(('+12V_USBC', X + 5.3, Y + 5.0))
        grid(f'PDN_PD{k}_VBUS', [103.9, 104.9], [yc - 2.7]); grid(f'PDN_PD{k}_VBUS', [105.7], [yc + 3.4, yc + 4.4, yc + 5.4, yc + 6.4])
    grid('+12V_USBC', [85.0, 86.0, 87.0, 88.0], [46.8])
    TRACKS += [('LOGIC_GND', F, .24, (85.1, 49.38), (84.45, 49.38)), ('LOGIC_GND', F, .24, (84.45, 49.38), (84.1, 49.95)),
               ('LOGIC_GND', F, .24, (86.9, 49.83), (87.6, 49.83)), ('LOGIC_GND', F, .24, (87.6, 49.83), (88.2, 49.7)),
               ('USBC_ILM', F, .2, (86.9, 49.38), (87.45, 49.38)), ('USBC_ILM', F, .2, (87.45, 49.38), (87.75, 48.75))]
    VIAS += [('LOGIC_GND', 84.1, 49.95), ('LOGIC_GND', 88.2, 49.7), ('USBC_ILM', 87.75, 48.75)]
    TRACKS += [('+12V_SUP', F, .3, (85.75, 50.6), (85.75, 51.2)), ('+12V_SUP', F, .3, (85.75, 51.2), (85.2, 51.75))]
    VIAS.append(('+12V_SUP', 85.2, 51.75))
    TRACKS.append(('PDN_PD2_EN', F, .2, (79.5 - 1.8, 39.8), (79.5 - 2.75, 39.8))); VIAS.append(('PDN_PD2_EN', 79.5 - 2.75, 39.8))
    # CC lines: connector stubs on F.Cu, side-by-side run on In2 (signals), vias by the CC resistors
    for k, X, Y, yc in STAGES:
        a5 = (107.14, yc + 1.25); b5 = (107.14, yc - 1.75); n1, n2 = f'PDN_PD{k}_CC1C', f'PDN_PD{k}_CC2C'
        v2 = (104.0, yc - 1.4); v1 = (104.7, yc + 1.25)
        TRACKS += [(n2, F, .2, b5, (105.2, yc - 1.75)), (n2, F, .2, (105.2, yc - 1.75), v2), (n1, F, .2, a5, v1)]
        VIAS += [(n2, *v2), (n1, *v1)]
        e2 = (X + 18.7, Y + 5.5); e1 = (X + 22.6, Y + 6.3)
        TRACKS += [(n2, I2, .2, v2, (104.0, Y + 5.5)), (n2, I2, .2, (104.0, Y + 5.5), e2), (n1, I2, .2, v1, (104.7, Y + 6.3)), (n1, I2, .2, (104.7, Y + 6.3), e1)]
        VIAS += [(n2, *e2), (n1, *e1)]
        q2, q1, qy, gx = X + 15.8, X + 20.0, Y + 2.4, X + 17.9
        m1, m2 = f'PDN_PD{k}_CC1M', f'PDN_PD{k}_CC2M'
        TRACKS += [('USB_CCG', F, .2, (q2 + .89, qy), (q1 - .89, qy)), ('USB_CCG', F, .2, (q2 - .89, qy), (q2 - 2.35, qy)), ('USB_CCG', F, .2, (q1 + .89, qy), (q1 + 2.05, qy)),
                   (m2, F, .2, (q2 - .89, qy - .65), (q2 - 2.15, qy - 1.25)), (m2, F, .2, (q2 + .89, qy + .65), (gx, qy + 1.3)),
                   (m1, F, .2, (q1 - .89, qy - .65), (gx, qy - 1.3)), (m1, F, .2, (q1 + .89, qy + .65), (q1 + 1.8, qy + 1.45))]
        TRACKS += [(f'PDN_PD{k}_ISN', F, .2, (X + 1.0, Y + 2.38), (X + 1.0, Y + 2.85)), (f'PDN_PD{k}_ISN', F, .2, (X + 1.0, Y + 2.85), (X + 1.3, Y + 3.15)),
                   (f'PDN_PD{k}_ISN', F, .2, (X + 1.3, Y + 3.15), (X + 1.3, Y + 3.75))]
        VIAS += [(f'PDN_PD{k}_ISN', X + 1.3, Y + 3.75), ('USB_CCG', gx, qy), ('USB_CCG', q2 - 2.35, qy), ('USB_CCG', q1 + 2.05, qy),
                 (m2, q2 - 2.15, qy - 1.25), (m2, gx, qy + 1.3), (m1, gx, qy - 1.3), (m1, q1 + 1.8, qy + 1.45)]

# ---------------- logic e-fuse and 12 V outlet: rigid shift (27, 1.15) ----------------
with at(DXE, 1.15):
    Z('+12V_SUP', F, U((85.0, 56.6, 89.95, 58.45), (89.95, 57.05, 92.95, 58.5), (92.8, 58.0, 93.8, 58.5)), 31)
    for L_ in (I3, BC): Z('+12V_SUP', L_, U((84.6, 56.4, 89.95, 58.6)), 31)
    Z('+12V_LOGIC', F, U((86.0, 51.3, 96.6, 56.2), (89.95, 55.0, 93.0, 56.95), (92.95, 55.0, 96.6, 57.95), (96.6, 54.5, 114.5, 61.4)), 32)
    LOG_BI = U((86.0, 51.3, 101.5, 56.0), (93.6, 55.5, 114.5, 61.4))
    Z('+12V_LOGIC', I3, LOG_BI, 32); Z('+12V_LOGIC', BC, LOG_BI, 32)
    Z('LOGIC_GND', F, U((89.25, 58.55, 92.95, 59.45), (90.1, 58.9, 92.95, 60.0), (92.0, 59.3, 93.95, 60.95)), 34, name='efuse GND')
    grid('+12V_SUP', [85.7, 86.7, 87.7, 88.7], [57.0, 58.0])
    grid('+12V_LOGIC', [89.8, 90.8, 91.8, 92.8, 93.8, 94.8, 95.8], [55.35]); grid('+12V_LOGIC', [97.0, 98.0, 99.0, 100.0], [55.2])
    VIAS.append(('LOGIC_GND', 93.6, 60.55))
    FORCED += [('LOGIC_GND', x, 59.42) for x in (90.65, 91.5, 92.35)]
    TRACKS += [('FAN_EN', F, .2, (89.59, 59.75), (88.5, 59.75)), ('FAN_EN', F, .2, (88.5, 59.75), (88.2, 60.05))]
    VIAS.append(('FAN_EN', 88.2, 60.05))
    # R_IMON pad 1 (LOGIC_IMON) drops to In2 at the lane start
    TRACKS += [('LOGIC_IMON', F, .2, (85.4, 63.95), (84.7, 64.95))]; VIAS.append(('LOGIC_IMON', 84.7, 64.95))
# ---------------- In2 lanes for the long signals (no pours on In2) ----------------
# FAN_EN: logic e-fuse -> y 67.0 W -> x 40.45 N to R_FAN_EN_T; LOGIC_IMON: y 66.1 W -> x 86.4 N toward the CUT cluster
TRACKS += [('FAN_EN', I2, .2, (115.2, 61.2), (115.2, 67.0)), ('FAN_EN', I2, .2, (115.2, 67.0), (40.45, 67.0)), ('FAN_EN', I2, .2, (40.45, 67.0), (40.45, 18.5)),
           ('FAN_EN', F, .2, (40.45, 19.68), (40.45, 18.5))]
VIAS.append(('FAN_EN', 40.45, 18.5))
# LOGIC_IMON trunk on In2: R_IMON via (111.7, 66.1) N to y 53.8 (between brick pins 7 and 6), W to x 86.4, N toward the CUT cluster; pin 9 joins from the E side (scripted below)
TRACKS += [('LOGIC_IMON', I2, .2, (111.7, 66.1), (111.7, 53.8)), ('LOGIC_IMON', I2, .2, (111.7, 53.8), (86.4, 53.8)), ('LOGIC_IMON', I2, .2, (86.4, 53.8), (86.4, 38.0))]

# ---------------- build ----------------
def add_zone(z):
    nc = c.classes[z['net']]
    k = pcb.ZONE(b); k.SetLayer(LAYERS[LAYER_NAMES.index(z['layer'])]); k.SetNet(b.FindNet(z['net'])); k.SetZoneName(z['name'])
    geom = z['geom']; polys = [geom] if geom.geom_type == 'Polygon' else list(geom.geoms)
    o = k.Outline()
    for p in polys:
        p = p.simplify(0.001)
        o.NewOutline()
        for x, y in list(p.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    k.SetLocalClearance(nm(nc['clearance'])); k.SetMinThickness(nm(.16 if z['name'] == 'fan chip GND' else .2))
    k.SetPadConnection(pcb.ZONE_CONNECTION_FULL); k.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    k.SetAssignedPriority(z['prio']); b.Add(k); z['zone'] = k

def add_via(net, x, y):
    nc = c.classes[net]
    v = pcb.PCB_VIA(b); v.SetPosition(vec(x, y)); v.SetWidth(nm(nc['via'])); v.SetDrill(nm(nc['drill']))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); return v

def add_track(net, layer, w, a, d):
    t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(LAYERS[LAYER_NAMES.index(layer)])
    t.SetWidth(nm(w)); t.SetNet(b.FindNet(net)); b.Add(t); return t

for z in ZONES: add_zone(z)
# plug labels on F.Silkscreen: 1.5 mm letters, beside the plug, with the plug limit
LABELS = [('LINK TO BOARD 1  20 A', 24.6, 26.0, 90), ('12 V TO LOGIC', 124.0, 49.4, 0), ('17.5 A MAX', 124.0, 51.0, 0),
          ('USB-C1 3A', 126.5, 6.4, 0), ('USB-C2 3A', 126.5, 26.4, 0), ('FAN2 3A', 74.25, 3.8, 0), ('FAN1 3A', 55.05, 6.85, 0), ('I2C 3.3V', 50.95, 25.0, 0)]
for txt, x, y, rot in LABELS:
    t = pcb.PCB_TEXT(b); t.SetText(txt); t.SetLayer(pcb.F_SilkS); t.SetPosition(vec(x, y))
    t.SetTextSize(pcb.VECTOR2I(nm(1.5 if txt != 'FAN1 3A' else 1.1), nm(1.5))); t.SetTextThickness(nm(.2)); t.SetTextAngleDegrees(rot); b.Add(t)
for z in b.Zones():   # hole keepouts restrict copper pour, tracks and vias; the hole pads themselves are allowed
    if z.GetIsRuleArea() and not z.GetZoneName().startswith('Isolation'):
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
for net, x, y in FORCED: add_via(net, x, y)
for t in TRACKS: add_track(*t)
# explicit vias are checked against pads and tracks only
eng0 = R.Engine(c, b); rejected = []
for net, x, y in VIAS:
    nc = c.classes[net]; code = b.FindNet(net).GetNetCode()
    if eng0.lib.router_clear_via(eng0.ptr, code, nc['via'], nc['clearance'], nc['drill'], x, y):
        eng0.add_track(add_via(net, x, y))
    else: rejected.append((net, x, y))

# ---------------- scripted escapes: stub + via at each end, Manhattan lane on In2 ----------------
LINKLOG = []
def link(net, a, bpt, lane, via_b=True, tail=None):
    """a, bpt: pad centres or F.Cu track ends. Via spot = nearest legal ring position, preferring the lane side."""
    nc = c.classes[net]; code = b.FindNet(net).GetNetCode(); w = nc['width']; clr = nc['clearance']
    def spot(pt):
        for r in [0.6 + 0.2 * i for i in range(14)]:
            cs = []
            for ang in range(0, 360, 15):
                v = (round(pt[0] + r * math.cos(math.radians(ang)), 3), round(pt[1] + r * math.sin(math.radians(ang)), 3))
                if eng0.clear(code, 0, w, clr, pt, v) and eng0.lib.router_clear_via(eng0.ptr, code, nc['via'], clr, nc['drill'], v[0], v[1]): cs.append(v)
            if cs: return min(cs, key=lambda v: abs(v[0] - lane))
        return None
    def drop(pt):
        v = spot(pt)
        if v is None: LINKLOG.append((net, pt, 'no via spot')); return None
        eng0.add_track(add_track(net, F, w, pt, v)); eng0.add_track(add_via(net, *v)); return v
    va = drop(a); vb = drop(bpt) if via_b else bpt
    if va is None or (via_b and vb is None): return
    pts = [va, (lane, va[1]), (lane, vb[1]), vb] if tail is None else [va] + tail(va)
    for p0, p1 in zip(pts, pts[1:]):
        if math.dist(p0, p1) < 1e-6: continue
        if not eng0.clear(code, 2, w, clr, p0, p1): LINKLOG.append((net, p0, p1, 'In2 segment blocked'))
        eng0.add_track(add_track(net, I2, w, p0, p1))
    LINKLOG.append((net, 'linked', va, vb))
def padxy(ref, num):
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == str(num)][0]; return (mm(p.GetPosition().x), mm(p.GetPosition().y))
link('PDN_PD2_EN', (103.75, 37.3), padxy('R_PD2_EN', 1), 98.0)
# plane-net pads stranded inside another net's hard zone get an adjacent via before the fill
def pad_xy(p): return mm(p.GetPosition().x), mm(p.GetPosition().y)
hard_geo = [(z, LAYER_NAMES.index(z['layer'])) for z in ZONES if z['hard']]
auto = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        n = p.GetNetname()
        if n not in ('LOGIC_GND', 'PWR_GND') or p.GetAttribute() == pcb.PAD_ATTRIB_PTH: continue
        sh = pad_shape(p, pcb.F_Cu)
        own = any(z['net'] == n and z['layer'] == F and z['geom'].intersects(sh) for z, li in hard_geo)
        foreign = any(z['net'] != n and z['layer'] == F and z['geom'].buffer(.3).intersects(sh) for z, li in hard_geo)
        if own or not foreign: continue
        x, y = pad_xy(p); x0, y0, x1, y1 = sh.bounds; nc = c.classes[n]; r = nc['via'] / 2
        for dx, dy in [(0, -1), (0, 1), (1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1)]:
            vx = x + dx * ((x1 - x0) / 2 + r + .05); vy = y + dy * ((y1 - y0) / 2 + r + .05)
            if eng0.lib.router_clear_via(eng0.ptr, p.GetNetCode(), nc['via'], nc['clearance'], nc['drill'], vx, vy):
                eng0.add_track(add_via(n, vx, vy)); auto.append((fp.GetReference(), p.GetNumber(), vx, vy)); break
        else: auto.append((fp.GetReference(), p.GetNumber(), None, None))
eng0.close()
fill(b)
print('rejected explicit vias:', rejected); print('auto plane vias:', auto, flush=True)

def fills(z):
    li = LAYER_NAMES.index(z['layer']); return li, shape(z['zone'].GetFilledPolysList(LAYERS[li]))

# ---------------- routing ----------------
start = time.monotonic(); deadline = start + A.seconds
eng = R.Engine(c, b)
for z in ZONES:
    if not z['hard']: continue
    li, g = fills(z)
    if not g.is_empty: eng.poly(g, b.FindNet(z['net']).GetNetCode(), li, c.classes[z['net']]['clearance'], kind=4 if li in (1, 2, 3, 4) else 0)
SAFE = 0.05   # grid fraction: 0.0025 mm; clearance passed to the search is reduced by the same amount
eng.lib.router_set_safety.argtypes = [ct.c_void_p, ct.c_double]; eng.lib.router_set_safety(eng.ptr, SAFE)
def search(net, nc, sources, targets, mask, deadline=None):
    if not sources or not targets: return None, 'no pad escape cells'
    nc = dict(nc, clearance=nc['clearance'] - SAFE * R.GRID)
    sa = (ct.c_int * (len(sources) * 3))(*[v for p in sorted(sources) for v in p])
    ta = (ct.c_int * (len(targets) * 3))(*[v for p in sorted(targets) for v in p])
    result = (ct.c_int * (300000 * 3))(); expanded = ct.c_int(); count = 0
    for padding in (2.5, 8, 150):
        remaining = deadline - time.monotonic() if deadline else 45
        if remaining <= 0: return None, 'board time limit'
        count = eng.lib.router_search(eng.ptr, net, -1, nc['width'], nc['clearance'], nc['via'], nc['drill'], sa, len(sources), ta, len(targets),
                                      mask, nc.get('via_cost_mm', 2.5), 6_000_000, min(20, remaining), padding, result, 300000, ct.byref(expanded))
        if count > 0: return [tuple(result[3 * i + j] for j in range(3)) for i in range(count)], None
    return None, {0: 'no legal path', -1: 'expansion limit', -2: 'search time limit', -3: 'path capacity'}.get(count, str(count))
added = []; failed = []
byn = {n: [] for n in c.nets}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() in byn: byn[p.GetNetname()].append(p)

def targets_for(name, pad, mask):
    nc = c.classes[name]; x, y = pad_xy(pad); out = set(); best = []
    for z in ZONES:
        if z['net'] != name or not z['target']: continue
        li, g = fills(z)
        if not (mask & (1 << li)) or g.is_empty: continue
        safe = g.buffer(-(max(nc['via'], nc['width']) / 2 + .05))
        if safe.is_empty: continue
        best.append((safe.distance(Point(x, y)), li, safe))
    if not best: return out
    d0 = min(q[0] for q in best)
    for d, li, safe in best:
        if d > d0 + 4: continue
        reach = Point(x, y).buffer(d0 + 4).intersection(safe)
        if reach.is_empty: continue
        pr = prep(reach); x0, y0, x1, y1 = reach.bounds; step = .25
        for i in range(int(x0 / step), int(x1 / step) + 2):
            for j in range(int(y0 / step), int(y1 / step) + 2):
                if pr.contains(Point(i * step, j * step)): out.add((round(i * step / R.GRID), round(j * step / R.GRID), li))
    return out

def touches_fill(name, pad):
    for z in ZONES:
        if z['net'] != name: continue
        li, g = fills(z)
        if pad.IsOnLayer(LAYERS[li]) and not g.is_empty and g.intersects(pad_shape(pad, LAYERS[li])):
            if z['hard'] or z['target'] or pad.GetAttribute() == pcb.PAD_ATTRIB_PTH: return True
    return False

def groups(name):
    """Connected groups of the net's existing tracks and vias, with the pads they touch."""
    items = [t for t in b.GetTracks() if t.GetNetname() == name]
    parent = list(range(len(items)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    geo = []
    for t in items:
        if t.Type() == pcb.PCB_VIA_T: q = t.GetPosition(); geo.append(Point(mm(q.x), mm(q.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2))
        else: geo.append(R.LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2))
    for i in range(len(items)):
        for j in range(i):
            a, d = items[i], items[j]
            same = a.Type() == pcb.PCB_VIA_T or d.Type() == pcb.PCB_VIA_T or a.GetLayer() == d.GetLayer()
            if same and geo[i].intersects(geo[j]): parent[find(i)] = find(j)
    out = {}
    for i, t in enumerate(items):
        g = out.setdefault(find(i), dict(cells=set(), pads=[], via=False))
        if t.Type() == pcb.PCB_VIA_T:
            q = t.GetPosition(); g['via'] = True
            g['cells'] |= {(round(mm(q.x) / R.GRID), round(mm(q.y) / R.GRID), l) for l in range(6)}
        else:
            li = LAYERS.index(t.GetLayer())
            for q in (t.GetStart(), t.GetEnd()): g['cells'].add((round(mm(q.x) / R.GRID), round(mm(q.y) / R.GRID), li))
    for p in byn[name]:
        for k, g in out.items():
            if any((items[i].Type() == pcb.PCB_VIA_T or p.IsOnLayer(items[i].GetLayer())) and geo[i].intersects(pad_shape(p, pcb.F_Cu if items[i].Type() == pcb.PCB_VIA_T else items[i].GetLayer()))
                   for i in range(len(items)) if find(i) == k):
                g['pads'].append(p); break
    return list(out.values())

def pad_has_track(pad):
    sh = None
    for t in b.GetTracks():
        if t.GetNetCode() != pad.GetNetCode() or t.Type() == pcb.PCB_VIA_T: continue
        if not pad.IsOnLayer(t.GetLayer()): continue
        sh = sh or pad_shape(pad, t.GetLayer())
        for q in (t.GetStart(), t.GetEnd()):
            if sh.covers(Point(mm(q.x), mm(q.y))): return True
    return False

def connect_pour(name):
    nc = c.classes[name]; code = b.FindNet(name).GetNetCode(); G = groups(name)
    mask = 59 if nc['method'] == 'plane' else 41
    for pad in byn[name]:
        if touches_fill(name, pad): continue
        grp = [g for g in G if any(q is pad or (q.GetParentFootprint().GetReference() == pad.GetParentFootprint().GetReference() and q.GetNumber() == pad.GetNumber()) for q in g['pads'])]
        if any(g['via'] for g in grp): continue
        src = eng.seeds(pad, mask)
        for g in grp: src |= {c_ for c_ in g['cells'] if mask & (1 << c_[2])}
        tg = targets_for(name, pad, mask)
        path, reason = search(code, nc, src, tg, mask, deadline=deadline) if tg else (None, 'no target fill')
        if path is None:
            # fall back to joining the nearest pad of the same net
            failed.append(dict(net=name, ref=pad.GetParentFootprint().GetReference(), pad=pad.GetNumber(), reason=reason)); continue
        R.lay(b, eng, name, nc, path, added)

def connect_signal(name, mask):
    nc = c.classes[name]; comps = []; done = set()
    for g in groups(name):
        cells = {c_ for c_ in g['cells'] if mask & (1 << c_[2]) or c_[2] in (0, 5)}
        for p in g['pads']: cells |= eng.seeds(p, mask); done.add((p.GetParentFootprint().GetReference(), p.GetNumber()))
        comps.append(dict(cells=cells, xy=[pad_xy(p) for p in g['pads']] or [(q[0] * R.GRID, q[1] * R.GRID) for q in list(g['cells'])[:1]], label=g['pads'][0] if g['pads'] else None))
    seen = set()
    for p in byn[name]:
        key = (p.GetParentFootprint().GetReference(), p.GetNumber())
        if key in done: continue
        if key in seen:   # second physical pad of the same pin: merge
            for cm in comps:
                if cm['label'] is not None and (cm['label'].GetParentFootprint().GetReference(), cm['label'].GetNumber()) == key: cm['cells'] |= eng.seeds(p, mask)
            continue
        seen.add(key); comps.append(dict(cells=eng.seeds(p, mask), xy=[pad_xy(p)], label=p))
    if len(comps) < 2: return
    cx = sum(x for cm in comps for x, y in cm['xy']) / sum(len(cm['xy']) for cm in comps)
    cy = sum(y for cm in comps for x, y in cm['xy']) / sum(len(cm['xy']) for cm in comps)
    first = max(comps, key=lambda cm: (len(cm['xy']) > 1, -min(math.dist((cx, cy), q) for q in cm['xy'])))
    left = [cm for cm in comps if cm is not first]; ntree = 0
    while True:   # a component that cannot reach the tree starts a further tree with the other failures
        tree = set(first['cells']); pts = list(first['xy']); miss = []; ntree += 1
        while left:
            cm = min(left, key=lambda cm: min(math.dist(a, t) for a in cm['xy'] for t in pts)); left.remove(cm)
            if cm['cells'] & tree: tree |= cm['cells']; pts += cm['xy']; continue
            path, reason = search(b.FindNet(name).GetNetCode(), nc, cm['cells'], tree, mask, deadline=deadline)
            if path is None: cm['reason'] = reason; miss.append(cm); continue
            R.lay(b, eng, name, nc, path, added); tree.update(path); tree |= cm['cells']; pts += cm['xy']
        if not miss: break
        lab = first['label'] if ntree > 1 else None
        if ntree > 1: failed.append(dict(net=name, ref=lab.GetParentFootprint().GetReference() if lab else 'track', pad=lab.GetNumber() if lab else '', reason='separate group'))
        if len(miss) == 1 or ntree > 4:
            for cm in miss:
                lab = cm['label']; failed.append(dict(net=name, ref=lab.GetParentFootprint().GetReference() if lab else 'track', pad=lab.GetNumber() if lab else '', reason=cm['reason']))
            break
        first, left = miss[0], miss[1:]

power = [n for n in c.nets if c.classes[n]['method'] in ('pour', 'plane') and byn[n]]
GROUNDS = ('LOGIC_GND', 'PWR_GND')
for n in sorted(power, key=lambda n: -c.classes[n]['current']):
    if n not in GROUNDS: connect_pour(n)
print(f'power pads done: {len(failed)} failed, {len(added)} items, {time.monotonic()-start:.1f}s', flush=True)
# CC resistor / capacitor ends of the CC lines join the In3 run vias on F.Cu
sig = [n for n in c.nets if c.classes[n]['method'] == 'track' and len(byn[n]) > 1]
def span(n):
    xs = [pad_xy(p)[0] for p in byn[n]]; ys = [pad_xy(p)[1] for p in byn[n]]
    return max(xs) - min(xs) + max(ys) - min(ys)
def prio(n):
    if n == 'PDN_ISO_3V3_IN': return -1
    if 'CC' in n or '_S' in n[-2:] or n.endswith('_SP') or n.endswith('_SN') or 'BST' in n: return 0
    if any(p.GetParentFootprint().GetReference() in FINE for p in byn[n]): return 1   # fine-pitch IC escapes before long nets box them in
    return 2
FINE = {'U_PDN_FAN_CTRL', 'U_PDN_PD_1', 'U_PDN_PD_2', 'U_LOGIC_EFUSE', 'U_USBC_EFUSE', 'U_FAN_EFUSE_1', 'U_FAN_EFUSE_2', 'U_PDN_I2C_ISO', 'U_I2C_BUF', 'U_USB_IOX'}
for i, n in enumerate(sorted(sig, key=lambda n: (prio(n), span(n)))):
    mask = A.signal_mask
    connect_signal(n, mask)
    if i % 25 == 0: print(f'{i}/{len(sig)} signals, {len(failed)} failed, {time.monotonic()-start:.1f}s', flush=True)
retry = sorted({f['net'] for f in failed if f['net'] in sig})
failed[:] = [f for f in failed if f['net'] not in retry]
for n in retry: connect_signal(n, A.signal_mask)
print(f'signals done: {len(failed)} failed after In2 retry of {len(retry)} nets', flush=True)
for n in GROUNDS: connect_pour(n)
# ground fill islands without a via or plated hole get stitching vias
fill(b); stitched = []; unstitched = []
for z in ZONES:
    if z['net'] not in GROUNDS or z['hard']: continue
    li, g = fills(z); code = b.FindNet(z['net']).GetNetCode(); nc = c.classes[z['net']]
    holes = [Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetCode() == code]
    holes += [Point(pad_xy(p)) for p in byn[z['net']] if p.GetAttribute() == pcb.PAD_ATTRIB_PTH]
    for poly in getattr(g, 'geoms', [g]):
        if poly.is_empty or any(poly.buffer(.05).contains(h) for h in holes): continue
        inner = poly.buffer(-(nc['via'] / 2 + .05))
        if inner.is_empty: unstitched.append((z['net'], LAYER_NAMES[li], round(poly.area, 2))); continue
        x0, y0, x1, y1 = inner.bounds; pts = [inner.representative_point().coords[0]]
        pts += [(x0 + i * .25, y0 + j * .25) for i in range(int((x1 - x0) / .25) + 1) for j in range(int((y1 - y0) / .25) + 1)]
        pi = prep(inner)
        for x, y in pts:
            if pi.contains(Point(x, y)) and eng.lib.router_clear_via(eng.ptr, code, nc['via'], nc['clearance'], nc['drill'], x, y):
                v = add_via(z['net'], x, y); eng.add_track(v); holes.append(Point(x, y)); stitched.append((z['net'], LAYER_NAMES[li], round(x, 2), round(y, 2))); break
        else: unstitched.append((z['net'], LAYER_NAMES[li], round(poly.area, 2)))
print('stitched islands:', len(stitched), 'no via spot:', unstitched, flush=True)
eng.close()
pcb.SaveBoard(str(c.pcb), b)
b = pcb.LoadBoard(str(c.pcb))
drc, removed = R.finish_copper(c, b)
res = dict(failed=failed, dangling_vias_removed=removed, drc_errors=sum(v['severity'] == 'error' for v in drc['violations']),
           unconnected=len(drc['unconnected_items']), parity=len(drc.get('schematic_parity', [])), rejected_vias=rejected, auto_vias=auto,
           seconds=round(time.monotonic() - start, 1), tracks=sum(t.Type() == pcb.PCB_TRACE_T for t in b.GetTracks()),
           vias=sum(t.Type() == pcb.PCB_VIA_T for t in b.GetTracks()))
res['links'] = LINKLOG
dump(c.out / 'copper.json', res)
import collections
print(json.dumps({k: v for k, v in res.items() if k not in ('failed', 'auto_vias')}, indent=1))
print(collections.Counter(v['type'] for v in drc['violations'] if v['severity'] == 'error'))
for f in failed: print('FAILED', f)
