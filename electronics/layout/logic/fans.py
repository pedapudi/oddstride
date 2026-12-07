#!/usr/bin/env python3
"""The Jetson 12 V outlet leaves the logic board; two 4-pin PWM fan headers take its place (2026-12-06).

Owner: the Jetson is powered from the power board's 12 V EXT outlet (with an XT30 Y-splitter if a USB-C PD board
also needs it); the fans move from the power board to this board; two headers, and more than two fans are
daisy-chained, so one header may carry two 5 W fans (0.83 A at 12 V).

Removed: the XT30 outlet J_ORIN_12V, the ATO fuse F_ORIN and its clips XF_ORIN_1/2, the eFuse U_EFUSE_ORIN and its
parts (R_ORIN_ILM, R_ORIN_ILM_B, C_ORIN_DVDT, R_ORIN_EN_T, R_ORIN_EN_B, C_ORIN_IN, C_ORIN_OUT, D_ORIN_OUT), and the
supervisor-commanded re-arm switch Q_ORIN_REARM. The board had no Jetson signal interface beyond this outlet
(the Jetson talks over Wi-Fi), so nothing else goes. The recovery expander's two outlet pins become spares with
the resistors they already had: P6 keeps its 10k pull-down (R_REC_P6_PD, moved next to the expander), P7 its
10k pull-up (R_REC_P7_PU, in place).

Each header (Molex 47053-1000, the part the power board used): pin 1 ground, pin 2 +12 V through its own
resettable fuse, pin 3 tach, pin 4 PWM.
  Fuse: BSMD1812-150-24V, the part F_AUX_5V already uses. Its purpose is to keep a shorted fan cable from holding
  the logic 12 V down; a jammed fan cuts its own current (the fan maker's locked-rotor shut-off). Hold 1.5 A at
  25 C, about 1.26 A at the 40 C bay air (D92) and 1.02 A at the 55.5 C logic ceiling, against 0.83 A for two
  5 W fans: 1.23x at the ceiling. A fan's start-up surge lasts well under the fuse's trip time (0.5 s at 8 A), so
  it does not trip. A hard short: the logic outlet on the power board current-limits until the fuse trips
  (tens of milliseconds at that current), so the logic board may brown out and restart. Accepted for a rare fault.
  PWM: AO3400A open drain on pin 4 (the fan pulls the line up inside, to 5 V at most), 10k gate pull-down: with
  the supervisor off or in reset the PWM line floats high and the fans run at full speed.
  Tach: 2.2k pull-up to +3V3_CLEAN on the header side (1.5 mA, within the fan maker's 1 to 5 mA), 10k in series
  to the supervisor pin: pin 2 (12 V) sits beside the tach pin, and a mis-plugged or damaged cable then puts under
  1 mA into the pin's clamp.
Supervisor (XIAO ESP32-S3) pins, its last four free ones: D8 PWM 1, D9 PWM 2, D10 tach 1, D7 tach 2 (D7 keeps its
test pad TP_SUP_D7 as a tach probe). D7 is the module's UART0 receive pin: firmware must not enable that UART.

Board: everything the outlet used goes (footprints, copper of its nets, its pad pours, the dead 5 V loop and the
LED's 12 V run under the new headers, the outlet's label). The headers sit on the north edge where the outlet
was; each fuse sits below its header's pin 2 on a 12 V feed pour joined to the input pour; the status-light
cluster moves into the freed area.
Then: motif_fanout.py for the new parts' ground, 3.3 V and 5 V pins, motif_finish.py signal for the signal nets,
label_spots.py for the labels, motif_finish.py unstub against the starting board.

usage (from electronics/): tools/.venv/bin/python layout/logic/fans.py   (writes tools/out/logic/fans-work/logic.kicad_pcb)
"""
import csv, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, nm, mm
from gen import schematic
from shapely.geometry import Polygon, Point, LineString

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = SRC / 'superseded/before-fans'          # sources before this change
REFB = OUT / 'superseded/before-fans'         # board, project and positions before this change
WORK = OUT / 'fans-work'
SOURCES = ('parts.csv', 'netlist.csv', 'positions.csv', 'netclasses.csv', 'subsystems.csv')

GONE = ['J_ORIN_12V', 'F_ORIN', 'XF_ORIN_1', 'XF_ORIN_2', 'U_EFUSE_ORIN', 'Q_ORIN_REARM', 'R_ORIN_ILM', 'R_ORIN_ILM_B',
        'C_ORIN_DVDT', 'R_ORIN_EN_T', 'R_ORIN_EN_B', 'C_ORIN_IN', 'C_ORIN_OUT', 'D_ORIN_OUT']
GONE_NETS = {'+12V_ORIN_IN', '+12V_ORIN_OUT', 'ORIN_EN', 'ORIN_DVDT', 'ORIN_ILM', 'ORIN_ILM_M', 'ORIN_REARM'}
RENAME = {'R_ORIN_REARM_PD': 'R_REC_P6_PD', 'R_ORIN_FLT_PU': 'R_REC_P7_PU'}
NETS = {'ORIN_FLT_N': 'SUP_REC_P7', 'ORIN_REARM': 'SUP_REC_P6', 'SUP_D7_GPIO': 'SUP_FAN2_TACH'}

R = 'Resistor_SMD:R_0603_1608Metric'
def res(ref, val, mpn, lcsc, note=''): return [ref, val + ' 1%', mpn, lcsc, R, 'FANS', '1', 'Basic', note]
NEW_PARTS, NEW_PINS = [], []
for i in (1, 2):
    NEW_PARTS += [
        [f'J_FAN_{i}', '4-pin fan header', '470531000', 'C240840', 'board:FanPinHeader_1x04_P2.54mm_Vertical', 'FANS', '1',
         'Extended', f'FAN {i}. 1 GND, 2 +12 V, 3 tach, 4 PWM. Up to two daisy-chained 5 W fans (0.83 A); 4 A per contact with 22 AWG.'],
        [f'F_FAN_{i}', 'PTC 1.5 A hold 24 V', 'BSMD1812-150-24V', 'C883153', 'Fuse:Fuse_1812_4532Metric', 'FANS', '1', 'Extended',
         'Keeps a shorted fan cable from holding the logic 12 V down. Hold 1.02 A at the 55.5 C logic ceiling; trip 3.0 A at 25 C'],
        [f'Q_FAN_{i}_PWM', 'AO3400A', 'AO3400A', 'C20917', 'Package_TO_SOT_SMD:SOT-23', 'FANS', '1', 'Basic',
         'Open-drain PWM; gate low (supervisor off or reset) means full speed'],
        res(f'R_FAN_{i}_PWM_PD', '10k', '0603WAF1002T5E', 'C25804', 'Holds the PWM switch off while the supervisor pin floats'),
        res(f'R_FAN_{i}_TACH_PU', '2.2k', '0603WAF2201T5E', 'C4190', 'Tach pull-up to 3.3 V, 1.5 mA'),
        res(f'R_FAN_{i}_TACH', '10k', '0603WAF1002T5E', 'C25804', 'Series to the supervisor pin: 12 V on the tach wire puts under 1 mA into its clamp'),
    ]
    NEW_PINS += [
        [f'J_FAN_{i}', '1', 'GND', 'LOGIC_GND'], [f'J_FAN_{i}', '2', '12V', f'FAN{i}_12V'],
        [f'J_FAN_{i}', '3', 'TACH', f'FAN{i}_TACH'], [f'J_FAN_{i}', '4', 'PWM', f'FAN{i}_PWM'], [f'J_FAN_{i}', '', 'mechanical', ''],
        [f'F_FAN_{i}', '1', '1', '+12V_LOGIC'], [f'F_FAN_{i}', '2', '2', f'FAN{i}_12V'],
        [f'Q_FAN_{i}_PWM', '1', 'G', f'SUP_FAN{i}_PWM'], [f'Q_FAN_{i}_PWM', '2', 'S', 'LOGIC_GND'], [f'Q_FAN_{i}_PWM', '3', 'D', f'FAN{i}_PWM'],
        [f'R_FAN_{i}_PWM_PD', '1', '1', f'SUP_FAN{i}_PWM'], [f'R_FAN_{i}_PWM_PD', '2', '2', 'LOGIC_GND'],
        [f'R_FAN_{i}_TACH_PU', '1', '1', '+3V3_CLEAN'], [f'R_FAN_{i}_TACH_PU', '2', '2', f'FAN{i}_TACH'],
        [f'R_FAN_{i}_TACH', '1', '1', f'FAN{i}_TACH'], [f'R_FAN_{i}_TACH', '2', '2', f'SUP_FAN{i}_TACH'],
    ]
SUP = {'9': 'SUP_FAN1_PWM', '10': 'SUP_FAN2_PWM', '11': 'SUP_FAN1_TACH', '8': 'SUP_FAN2_TACH'}

# placement (x, y, rotation); header pin 1 coordinates. The row: J_FAN_1's pin 1 pad keeps 0.2 mm from the
# M3 hole's copper keepout (x 25.61); the headers' courtyards are 3 mm apart (verify D40).
PLACE = {
    'J_FAN_1': (26.85, 3.4, 0), 'J_FAN_2': (41.04, 3.4, 0),
    # each fuse under its header's pin 2: pin 2 (the output) north, pin 1 on the 12 V feed
    'F_FAN_1': (26.85 + 2.54, 12.6, 90), 'F_FAN_2': (41.04 + 2.54, 12.6, 90),
    'Q_FAN_1_PWM': (37.6, 9.0, 0), 'R_FAN_1_PWM_PD': (37.6, 12.0, 0),
    'Q_FAN_2_PWM': (53.6, 8.2, 90), 'R_FAN_2_PWM_PD': (56.3, 8.5, 90),
    # tach resistors over the 3.3 V plane on In3 (x > 39)
    'R_FAN_1_TACH_PU': (39.6, 17.6, 270), 'R_FAN_1_TACH': (39.6, 20.7, 270),
    'R_FAN_2_TACH_PU': (41.4, 17.6, 270), 'R_FAN_2_TACH': (41.4, 20.7, 270),
    # the status-light cluster, moved off the header row: the 12 V resistor's pin 1 lands on the fan feed
    'LED_BI_PWR_12V_5V': (31.6, 17.6, 0), 'R_LED_LOGIC_12V': (33.9, 16.0, 270), 'R_LED_LOGIC_5V': (33.9, 19.4, 90),
}
FREE = {}   # none: every moved or new part has a chosen place; R_REC_P6_PD goes beside the expander (free_spot)


def backup():
    for name in SOURCES:
        shutil.copy2(REF / name, SRC / name)
    shutil.copy2(REFB / 'positions.csv', OUT / 'positions.csv')
    for name in ('FanPinHeader_1x04_P2.54mm_Vertical.kicad_mod',):
        for d in (SRC / 'lib.pretty', OUT / 'lib.pretty'):
            if not (d / name).exists(): shutil.copy2(E / 'pdn2/lib.pretty' / name, d / name)


def edit_csv(path, fn):
    with path.open(newline='') as f: rows = list(csv.reader(f))
    with path.open('w', newline='') as f: csv.writer(f, lineterminator='\n').writerows(fn(rows))


def sources():
    def parts(rows):
        out = [r for r in rows if r[0] not in GONE]
        for r in out:
            if r[0] == 'R_ORIN_REARM_PD': r[0] = RENAME[r[0]]; r[5] = 'SUPERVISOR'; r[8] = 'Spare expander pin P6 held low.'
            elif r[0] == 'R_ORIN_FLT_PU': r[0] = RENAME[r[0]]; r[8] = 'Spare expander pin P7 held high.'
            elif r[0] == 'U_RECOVERY':
                r[8] = '7-bit address 0x22. P0–P4 sink or release. P5 and P6 spare with pull-downs, P7 spare with a pull-up.'
            elif r[0] == 'TP_SUP_D7': r[8] = 'Bare SMD access beside J_EXP_SUP; fan 2 tach probe'
        return out + NEW_PARTS
    def netlist(rows):
        out = [r for r in rows if r[0] not in GONE]
        for r in out:
            r[0] = RENAME.get(r[0], r[0]); r[3] = NETS.get(r[3], r[3])
            if r[0] == 'U_XIAO_SUP_5' and r[1] in SUP: r[3] = SUP[r[1]]
        return out + NEW_PINS
    def positions(rows):
        out = [r for r in rows if r[0] not in GONE]
        for r in out: r[0] = RENAME.get(r[0], r[0])
        return out
    def netclasses(rows):
        out = []
        for r in rows:
            if r[0] == 'P12V_ORIN':
                r = ['P12V_FAN', 'FAN1_12V FAN2_12V', '3.0', '0.8', '0.16', '0.3', '0.6', 'pour', '', '',
                     'Fan fuse output: the fuse trip current at 25 C (the most it can pass indefinitely).']
            out.append(r)
        return out
    def subsystems(rows):
        for r in rows:
            if r[0] == 'POWER_IN': r[1] = '12 V input and wire taps'; r[4] = 'XT30 input on the north edge; solder-wire taps near west and south edges'
        return rows + [['FANS', 'Two PWM fan headers', 'N', 'POWER_IN SUPERVISOR',
                        'One resettable fuse per header; PWM and tach to the supervisor']]
    edit_csv(SRC / 'parts.csv', parts); edit_csv(SRC / 'netlist.csv', netlist)
    edit_csv(SRC / 'positions.csv', positions); edit_csv(OUT / 'positions.csv', positions)
    edit_csv(SRC / 'netclasses.csv', netclasses); edit_csv(SRC / 'subsystems.csv', subsystems)


def regenerate_schematic():
    c = Contract(SRC); WORK.mkdir(exist_ok=True); c.out = WORK
    root, meta = schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    return c, root, meta


def zone(b, net, layer, prio, pts, name):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetZoneName(name)
    z.SetAssignedPriority(prio); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetMinThickness(nm(.2))
    z.SetLocalClearance(nm(.2)); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))
    b.Add(z); return z


def poly_of(z):
    o = z.Outline().Outline(0); return Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])


def strip(b):
    """Everything the outlet used, plus copper that the new headers would sit on and no longer serves anything."""
    gone_pads = []
    for r in GONE:
        f = b.FindFootprintByReference(r)
        for p in f.Pads():
            s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE)
            gone_pads.append((p.GetNetname(), Polygon([(mm(s.Outline(0).CPoint(j).x), mm(s.Outline(0).CPoint(j).y)) for j in range(s.Outline(0).PointCount())])))
        b.RemoveNative(f)
    keep_pads = [(p.GetNetname(), Point(mm(p.GetPosition().x), mm(p.GetPosition().y))) for f in b.GetFootprints() for p in f.Pads()]
    n = 0
    dead12 = {((26.99, 16.24), (28.2, 17.45)), ((28.2, 17.45), (36.69, 17.45)), ((36.69, 17.45), (37.9, 16.24)), ((37.9, 16.24), (43.52, 10.62))}
    for t in list(b.GetTracks()):
        nn = t.GetNetname(); s, e = t.GetStart(), t.GetEnd()
        se = ((round(mm(s.x), 2), round(mm(s.y), 2)), (round(mm(e.x), 2), round(mm(e.y), 2)))
        if nn in GONE_NETS - {'ORIN_REARM'}: b.RemoveNative(t); n += 1
        elif nn == 'ORIN_REARM': b.RemoveNative(t); n += 1      # the expander end gets a new pull-down beside it
        elif nn == '+12V_LOGIC' and (se in dead12 or (t.Type() == pcb.PCB_VIA_T and se[0] == (43.52, 10.62))):
            b.RemoveNative(t); n += 1                            # the LED's 12 V run; the LED moves onto the fan feed
        elif nn == '+5V_SYS' and t.Type() != pcb.PCB_VIA_T and t.GetLayer() in (pcb.In2_Cu, pcb.F_Cu) and mm(s.y) < 2.6 and mm(e.y) < 2.6 and 48 < mm(s.x) < 58:
            b.RemoveNative(t); n += 1                            # the dead 5 V loop under J_FAN_2's pin 4
        elif nn == '+5V_SYS' and t.Type() == pcb.PCB_VIA_T and se[0] in ((48.65, 2.25), (57.2, 1.7), (47.78, 6.6)):
            b.RemoveNative(t); n += 1
        elif nn == 'LOGIC_GND' and t.Type() == pcb.PCB_VIA_T and se[0] == (45.25, 9.55):
            b.RemoveNative(t); n += 1                            # a stitching via under F_FAN_2's pin 2
        elif nn == 'LED_LOGIC_12V_A' or nn == 'LED_LOGIC_5V_A' or (nn == 'LOGIC_GND' and t.Type() == pcb.PCB_VIA_T and mm(s.y) < 7.5 and 39 < mm(s.x) < 51):
            b.RemoveNative(t); n += 1                            # the status-light cluster's links; it moves
    print('tracks and vias removed', n)
    zn = 0
    for z in list(b.Zones()):
        if z.GetIsRuleArea(): continue
        nn = z.GetNetname(); P = poly_of(z); x0, y0, x1, y1 = P.bounds
        if nn in GONE_NETS: b.RemoveNative(z); zn += 1; continue
        if nn == '+12V_LOGIC' and z.GetZoneName().endswith('motif landing') and abs(x0 - 42.95) < .05: b.RemoveNative(z); zn += 1; continue
        if nn == '+5V_SYS' and z.GetZoneName().endswith('motif drop') and abs(x0 - 47.48) < .05: b.RemoveNative(z); zn += 1; continue
        if nn == 'LOGIC_GND' and z.GetZoneName().endswith(('motif drop', 'pad connection')) and y1 < 7.5 and x0 > 39 and x1 < 51:
            b.RemoveNative(z); zn += 1; continue                 # the LED's ground drops
        if z.Outline().OutlineCount() != 1 or P.area > 80: continue
        hit = any(pn == nn and P.intersects(pp) for pn, pp in gone_pads)
        still = any(pn == nn and P.contains(pt) for pn, pt in keep_pads)
        if hit and not still: b.RemoveNative(z); zn += 1
    print('zones removed', zn)
    for d in list(b.GetDrawings()):           # the outlet's label
        if isinstance(d, pcb.PCB_TEXT) and d.GetText() in ('12V 3.9A', '10A FUSE'): b.RemoveNative(d)
    for old, new in NETS.items():
        if b.FindNet(new) is None: b.Add(pcb.NETINFO_ITEM(b, new, max(b.GetNetsByNetcode().keys()) + 1))
        for t in b.GetTracks():
            if t.GetNetname() == old: t.SetNet(b.FindNet(new))
        for z in b.Zones():
            if z.GetNetname() == old: z.SetNet(b.FindNet(new))
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == old: p.SetNet(b.FindNet(new))


def add_part(c, b, ref, xyr, path):
    f = c.footprint(c.byref[ref])
    f.SetPosition(pcb.VECTOR2I(nm(xyr[0]), nm(xyr[1]))); f.SetOrientationDegrees(xyr[2])
    f.SetPath(pcb.KIID_PATH(path)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    b.Add(f)
    for p in f.Pads():
        if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH: continue
        row = c.pins[ref, p.GetNumber()]; net = row['net']
        p.SetPinFunction(row['pin_name']); p.SetPinType('passive' if net else 'no_connect')
        if not net:
            net = c.nc_names.get((ref, p.GetNumber()), f'unconnected-({ref}-{row["pin_name"]}-Pad{p.GetNumber()})')
        if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net, max(b.GetNetsByNetcode().keys()) + 1))
        p.SetNet(b.FindNet(net))
        if ref.startswith('J_FAN') and p.GetNumber() in ('1', '2'): p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    return f


def power_copper(b):
    """Top-layer pours: the 12 V feed under both fuses' pin 1, joined to the input pour on F.Cu and to the B.Cu
    12 V region by vias; each fuse's pin 2 to its header's pin 2."""
    F = pcb.F_Cu
    zone(b, '+12V_LOGIC', F, 460, [(22.0, 14.0), (45.0, 14.0), (45.0, 15.6), (30.0, 15.6), (30.0, 16.9), (26.0, 16.9),
                                    (26.0, 18.8), (22.0, 18.8)], '+12V_LOGIC fan feed')
    for i, px in ((1, 26.85 + 2.54), (2, 41.04 + 2.54)):
        zone(b, f'FAN{i}_12V', F, 461, [(px - 1.05, 2.3), (px + 1.0, 2.3), (px + 1.0, 10.6), (px - 1.05, 10.6)], f'FAN{i}_12V output')
    # vias from the feed to the B.Cu 12 V region (it reaches x 25.4 here), clear of all other copper
    from motif_power import add_vias
    from shapely.geometry import box
    got = add_vias(b, '+12V_LOGIC', box(22.2, 14.1, 25.3, 18.7), 9, (24.8, 15.0), [])
    print('feed vias', got)


def board(c, root, meta):
    import free_spot as fs
    b = pcb.LoadBoard(str(REFB / 'logic.kicad_pcb'))
    strip(b)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    for old, new in RENAME.items():
        f = b.FindFootprintByReference(old); f.SetReference(new); f.SetPath(pcb.KIID_PATH(path(new)))
    for p in b.FindFootprintByReference('U_XIAO_SUP_5').Pads():
        if p.GetNumber() in SUP:
            n = SUP[p.GetNumber()]
            if b.FindNet(n) is None: b.Add(pcb.NETINFO_ITEM(b, n, max(b.GetNetsByNetcode().keys()) + 1))
            p.SetNet(b.FindNet(n)); p.SetPinType('passive')
    for ref, xyr in PLACE.items():
        if b.FindFootprintByReference(ref) is None: add_part(c, b, ref, xyr, path(ref))
        else: fs.move(b, ref, xyr)
    for ref in FREE:
        if b.FindFootprintByReference(ref) is None: add_part(c, b, ref, (FREE[ref][0], FREE[ref][1], 0), path(ref))
    power_copper(b)
    # labels under each header's centre, in the strip between its courtyard and the fuse (same style as the
    # board's other plug labels)
    proto = next(d for d in b.GetDrawings() if isinstance(d, pcb.PCB_TEXT) and d.GetText() == 'RGB IO')
    for i, ref in ((1, 'J_FAN_1'), (2, 'J_FAN_2')):
        t = proto.Duplicate(); t.SetText(f'FAN {i}'); t.SetTextAngleDegrees(0)
        t.SetPosition(pcb.VECTOR2I(nm(PLACE[ref][0] + 3.81), nm(8.35))); b.Add(t)
    # the moved pull-down: beside the expander's P6 pin
    rp = next(p for p in b.FindFootprintByReference('U_RECOVERY').Pads() if p.GetNumber() == '11').GetPosition()
    for ref, near in [('R_REC_P6_PD', (mm(rp.x), mm(rp.y)))] + list(FREE.items()):
        f = b.FindFootprintByReference(ref); f.SetPosition(pcb.VECTOR2I(nm(150), nm(150)))
        spot = fs.find(b, ref, near, reach=8)
        if not spot: print('no free place for', ref); continue
        fs.move(b, ref, spot); print('placed', ref, spot)
    # placement table rows for every new or moved part, from the board
    moved = [*PLACE, 'R_REC_P6_PD']
    def pos(rows):
        have = {r[0] for r in rows}
        for ref in moved:
            f = b.FindFootprintByReference(ref); q = f.GetPosition()
            row = [ref, f'{mm(q.x):g}', f'{mm(q.y):g}', f'{f.GetOrientationDegrees() % 360:g}', 'top']
            if ref in have: rows = [row if r[0] == ref else r for r in rows]
            else: rows.append(row)
        return rows
    edit_csv(SRC / 'positions.csv', pos); edit_csv(OUT / 'positions.csv', pos)
    b.BuildConnectivity(); pcb.ZONE_FILLER(b).Fill(b.Zones())
    WORK.mkdir(exist_ok=True)
    pcb.SaveBoard(str(WORK / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):
        shutil.copy2(REFB / name, WORK / name)
    from common import overlaps
    print('courtyard overlaps', [o for o in overlaps(b) if any(r.startswith(('J_FAN', 'F_FAN', 'R_FAN', 'Q_FAN', 'R_LED', 'LED_BI', 'R_REC_P6')) for r in o)])


def main():
    backup(); sources()
    c, root, meta = regenerate_schematic()
    board(c, root, meta)


if __name__ == '__main__':
    main()
