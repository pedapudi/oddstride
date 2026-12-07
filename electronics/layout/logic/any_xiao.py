#!/usr/bin/env python3
"""Supervisor socket for any ESP32 XIAO (2026-12-07): edge pins only, board 3.3 V, optional LiPo, USB-C flashing.

Owner: "are you overfitting for a particular xiao board? ... can i substitute between xiao s3 or c5?";
"i want to be able to switch between different xiao boards. let's make lipo optional. flashing the supervisor
from the orange pi or jetson is still desirable."

Why the board was tied to the XIAO ESP32-S3: eight spring contacts landed on S3-only underside pads (MTDI/MTDO for
CAN, MTCK for 5 V power-good, MTMS spare, EN, USB D-/D+, VBAT). Every XIAO puts those pads somewhere else, or has
none. Now every supervisor signal uses the 14 edge pins, which all XIAO modules share.

Pin plan (S3 / C5 GPIO; the reasons are the boot straps and UART0, from the Espressif datasheets):
  D0 RGB data (unchanged)            D1 sync in (unchanged)
  D2, D3 expansion only, no board load: S3 GPIO3 and C5 GPIO25/GPIO7 are strap pins
  D4/D5 I2C (unchanged)
  D6 fan 2 tach: UART0 TX carries the ROM boot log at reset; into a 10k series resistor that is harmless
  D7 fan PWM, both headers: UART0 RX is an input in the ROM and the download loader, so the 2.2k gate pull-down
     keeps the fans at full speed whenever firmware is not driving the pin (2.2k against the pin's own weak
     pull-up, about 45k, holds the gate under 0.25 V)
  D8 CAN RX, D9 CAN TX: not straps on S3, C5 or C6; on a C3 they are GPIO8/9, and the TX pull-up keeps GPIO9 high
     (normal boot) while the idle bus keeps GPIO8 high. CAN TX never sits on UART0 TX (boot log on the bus)
  D10 fan 1 tach (unchanged)
LOGIC_5V_PGOOD moves to expander P6 (its pull-down leaves; the power-good line has its own pull-up). Expander P5
reaches J_EXP_SUP pin 7 in place of D6.

3.3 V: every board load that hung on the module's regulator (I2C pull-ups, CAN transceiver VIO, TX pull-up and
activity light, expander, display, power-board link, expansion port) moves to the board's +3V3_CLEAN, the rail
that already serves the limb modules' transceivers and pull-ups. The module's own 3.3 V pin is left open, so its
regulator powers only the module. Both rails come from +5V_SYS. A LiPo on the module's pads keeps the module (and
its radio) alive without main power; the board rail is then off (see placement_notes.md).

LiPo: J_LIPO_UPS_BACKUP, its spring contact and C_SUP_VBAT leave. Reset: the EN contact leaves, so
SW_BTN_SUP_RST and the RGB header's reset and MTMS pins lose their purpose; the module keeps its own buttons, and
esptool resets it over USB. USB: a USB-C receptacle J_USBC_SUP (same part as the board's other USB-C ports) sits
between the socket rows under the module's USB end, mouth toward the module's own USB-C port; a short C-to-C cable
links the two. D+/D- come from hub 2 port 2 through the existing Q_SUP_USB_DM/DP. VBUS, CC and SBU are open.

usage (from electronics/): tools/.venv/bin/python layout/logic/any_xiao.py   (writes tools/out/logic/any-xiao-work/)
"""
import csv, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, nm, mm
from gen import schematic
from shapely.geometry import Polygon, Point

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = SRC / 'superseded/before-any-xiao'
REFB = OUT / 'superseded/before-any-xiao'
WORK = OUT / 'any-xiao-work'
SOURCES = ('parts.csv', 'netlist.csv', 'positions.csv', 'netclasses.csv', 'subsystems.csv')

GONE = [f'POGO_SUP_{p}' for p in ('MTDI', 'MTDO', 'EN', 'MTMS', 'MTCK', 'USB_DM', 'USB_DP', 'VBAT')] + [
    'J_LIPO_UPS_BACKUP', 'C_SUP_VBAT', 'SW_BTN_SUP_RST', 'R_REC_P6_PD', 'R_FAN_2_PWM_PD', 'C_XIAO_SUP_3V3']
RENAME = {'R_FAN_1_PWM_PD': 'R_FAN_PWM_PD'}
MOVED = {'D_XIAO_SUP_VBUS': None}   # the receptacle takes its place; nearest free spot to module pin 14 (42.18, 63.22)
MOVED_NEAR = {'D_XIAO_SUP_VBUS': (41.0, 67.5)}
S3 = 'XIAO_SUP_3V3_LOCAL'
# nets whose copper is laid again from scratch (their ends moved); the rest keep their copper
REDO = {S3, 'LIPO_UPS_VBAT_BUS', 'LIPO_IN', 'XIAO_SUP_NRST_PAD', 'SUP_MTMS_SPARE', 'SUP_D6_GPIO', 'SUP_FAN1_PWM',
        'SUP_FAN2_PWM', 'SUP_FAN2_TACH', 'SUP_REC_P6', 'XIAO_SUP_USB_DM', 'XIAO_SUP_USB_DP', 'SUP_TWAI1_RX_NET',
        'XIAO_SUP_VBUS_5V_IN'}
MODULE = {'7': 'SUP_FAN2_TACH', '8': 'SUP_FAN_PWM', '9': 'SUP_TWAI1_RX_NET', '10': 'SUP_TWAI1_TX_NET',
          '11': 'SUP_FAN1_TACH', '12': ''}
USBC = 'J_USBC_SUP'
NEW_REFS = set()   # parts added by later scripts (buck_rt6243.py), whose open pins take their no-connect names
NEW_NC = {('U_XIAO_SUP_5', '12'), ('J_SUP_RGB_GPIO', '5'), ('J_SUP_RGB_GPIO', '6')}
PLACE_NEW = {USBC: (49.8, 62.3, 0)}   # mouth (y + 3.65) at the module's USB end, 66.0; courtyard between socket rows

NEW_PARTS = [[USBC, 'USB-C 16 pin', 'TYPE-C-31-M-12', 'C165948', 'board:USB_C_HRO_TYPE-C-31-M-12_WideShellPads',
              'SUPERVISOR', '1', 'Extended',
              'Supervisor flashing and console: hub 2 port 2 D+/D- only; VBUS (paired pads only, nothing else), CC and SBU open. A 10-20 cm USB 2.0 '
              'C-to-C cable joins it to the module\'s own USB-C port. Same part as the board\'s other USB-C ports']]
NEW_PINS = [[USBC, '', 'mechanical', '']] + [[USBC, p, n, net] for p, n, net in (
    ('A1', 'GND', 'LOGIC_GND'), ('A4', 'VBUS', 'SUP_USBC_VBUS_OPEN1'), ('A5', 'CC1', ''), ('A6', 'DP1', 'XIAO_SUP_USB_DP'),
    ('A7', 'DN1', 'XIAO_SUP_USB_DM'), ('A8', 'SBU1', ''), ('A9', 'VBUS', 'SUP_USBC_VBUS_OPEN2'), ('B1', 'GND', 'LOGIC_GND'),
    ('B4', 'VBUS', 'SUP_USBC_VBUS_OPEN2'), ('B5', 'CC2', ''), ('B6', 'DP2', 'XIAO_SUP_USB_DP'), ('B7', 'DN2', 'XIAO_SUP_USB_DM'),
    ('B8', 'SBU2', ''), ('B9', 'VBUS', 'SUP_USBC_VBUS_OPEN1'), ('S1', 'SHIELD', 'LOGIC_GND'), ('A12', 'GND', 'LOGIC_GND'),
    ('B12', 'GND', 'LOGIC_GND'))]

NOTES = {
    'U_XIAO_SUP_5': ('XIAO ESP32 (S3, C5, C6 or C3)', 'Module electrical footprint and strap slots; edge pins only, '
                     'no underside contacts. Two separately populated 8.5 mm socket rows use its plated holes. '
                     'Pin 12 (module 3.3 V) is open: the module regulator powers only the module.'),
    'U_SUP_CANFD_PHY': (None, 'Internal bus. TXD from supervisor D9, RXD to D8. VIO on +3V3_CLEAN. Rated for CAN FD '
                        'data phases to 5 Mbit/s (NXP TJA1051 sheet); bus speed is a firmware choice (D109).'),
    'LED_BI_CANFD_ACT': (None, 'Green indicates dominant bits transmitted by the supervisor. The TX pin (D9) sinks '
                         'the LED through 470 ohms.'),
    'R_FAN_PWM_PD': ('2.2k 1%', 'Holds both PWM switches off while the supervisor pin floats (reset, ROM, download '
                     'loader): 2.2k against the module pin\'s weak pull-up keeps the gate under 0.25 V'),
    'Q_FAN_1_PWM': (None, 'Open-drain PWM; gate low (supervisor off, reset or loader) means full speed. Gate on '
                    'supervisor D7 with Q_FAN_2_PWM'),
    'Q_FAN_2_PWM': (None, 'Open-drain PWM; gate low (supervisor off, reset or loader) means full speed. Gate on '
                    'supervisor D7 with Q_FAN_1_PWM'),
    'J_SUP_RGB_GPIO': (None, 'Factory fitted, through-hole (D64). Pins: 1 +5 V (F_AUX_5V), 2 ground, 3 RGB data '
                       'out, 4 supervisor D2 GPIO (3.3 V, no driver; D70), 5 and 6 open (were MTMS and reset)'),
    'U_RECOVERY': (None, '7-bit address 0x22, on +3V3_CLEAN. P0–P4 sink or release. P5 spare with a pull-down, on '
                   'J_EXP_SUP pin 7. P6 reads LOGIC_5V_PGOOD. P7 spare with a pull-up.'),
    'J_EXP_SUP': (None, 'Pins 1–8: GND, 3V3 (+3V3_CLEAN), SDA, SCL, D2, D3, expander P5, GND.'),
    'TP_SUP_D7': (None, 'Bare SMD access beside J_EXP_SUP; fan PWM probe (supervisor D7)'),
    'TP_SUP_REC_P5': (None, 'Bare SMD access beside J_EXP_SUP; also on J_EXP_SUP pin 7'),
    'Q_SUP_USB_DM': (None, 'Opens the USB wire when main 5 V is off (a module on its own LiPo stays powered)'),
    'Q_SUP_USB_DP': (None, 'Opens the USB wire when main 5 V is off (a module on its own LiPo stays powered)'),
    'J_QWIIC_SUP_PDN': (None, 'Pin 1 grounded locally. Remote pin 1 remains open. The 12 V XT30 carries the '
                        'board-to-board return. Pin 2 on +3V3_CLEAN.'),
}


def edit_csv(path, fn):
    with path.open(newline='') as f: rows = list(csv.reader(f))
    with path.open('w', newline='') as f: csv.writer(f, lineterminator='\n').writerows(fn(rows))


def backup():
    for name in SOURCES:
        shutil.copy2(REF / name, SRC / name)
    shutil.copy2(REFB / 'positions.csv', OUT / 'positions.csv')


def sources():
    def parts(rows):
        out = [r for r in rows if r[0] not in GONE]
        for r in out:
            r[0] = RENAME.get(r[0], r[0])
            if r[0] in NOTES:
                v, n = NOTES[r[0]]
                if v: r[1] = v
                r[8] = n
            if r[0] == 'R_FAN_PWM_PD': r[2], r[3] = '0603WAF2201T5E', 'C4190'
        return out + NEW_PARTS

    def netlist(rows):
        out = [r for r in rows if r[0] not in GONE]
        for r in out:
            r[0] = RENAME.get(r[0], r[0])
            if r[3] == S3: r[3] = '+3V3_CLEAN'
            if r[0] == 'U_XIAO_SUP_5' and r[1] in MODULE: r[3] = MODULE[r[1]]
            if r[0] in ('Q_FAN_1_PWM', 'Q_FAN_2_PWM') and r[1] == '1': r[3] = 'SUP_FAN_PWM'
            if r[0] == 'R_FAN_PWM_PD' and r[1] == '1': r[3] = 'SUP_FAN_PWM'
            if r[0] == 'TP_SUP_D7': r[3] = 'SUP_FAN_PWM'
            if r[0] == 'J_EXP_SUP' and r[1] == '7': r[2], r[3] = 'P5', 'SUP_REC_P5'
            if r[0] == 'U_RECOVERY' and r[1] == '11': r[3] = 'LOGIC_5V_PGOOD'
            if r[0] == 'J_SUP_RGB_GPIO' and r[1] in ('5', '6'): r[2], r[3] = 'NC', ''
        return out + NEW_PINS

    def positions(rows):
        out = [r for r in rows if r[0] not in GONE]
        for r in out:
            r[0] = RENAME.get(r[0], r[0])
        return out + [[k, f'{x:g}', f'{y:g}', f'{a:g}', 'top'] for k, (x, y, a) in PLACE_NEW.items()]

    def netclasses(rows):
        for r in rows:
            if r[0] == 'P5V_AUX': r[1] = '+5V_AUX'
            if r[0] == 'PMOD': r[1] = 'XIAO*_VBUS_5V_IN XIAO_SUP_VBUS_5V_IN XIAO*_3V3_LOCAL*'
        return rows

    def subsystems(rows):
        for r in rows:
            if r[0] == 'SUPERVISOR':
                r[4] = ('Any ESP32 XIAO on edge pins only. Expansion and recovery on SUP_I2C (+3V3_CLEAN). USB-C '
                        'receptacle under the module end for flashing from the host.')
            if r[0] == 'SUP_CAN':
                r[1] = 'Supervisor internal CAN'; r[4] = 'Module TWAI on D9 TX / D8 RX through the TJA1051T/3.'
        return rows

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


def pad_polys(f):
    out = []
    for p in f.Pads():
        s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE)
        o = s.Outline(0)
        out.append((p.GetNetname(), Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])))
    return out


def poly_of(z):
    o = z.Outline().Outline(0); return Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])


def strip(b):
    gone_pads = []
    for r in GONE:
        f = b.FindFootprintByReference(r); gone_pads += pad_polys(f); b.RemoveNative(f)
    for r in MOVED:
        gone_pads += pad_polys(b.FindFootprintByReference(r))
    n = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() in REDO: b.RemoveNative(t); n += 1
    print('tracks and vias removed', n)
    keep_pads = [(p.GetNetname(), Point(mm(p.GetPosition().x), mm(p.GetPosition().y)))
                 for f in b.GetFootprints() if f.GetReference() not in MOVED for p in f.Pads()]
    zn = 0
    for z in list(b.Zones()):
        if z.GetIsRuleArea(): continue
        nn = z.GetNetname()
        if nn in REDO: b.RemoveNative(z); zn += 1; continue
        if z.Outline().OutlineCount() != 1: continue
        P = poly_of(z)
        if P.area > 80: continue
        hit = any(pn == nn and P.intersects(pp) for pn, pp in gone_pads)
        still = any(pn == nn and P.contains(pt) for pn, pt in keep_pads)
        if hit and not still: b.RemoveNative(z); zn += 1
    print('zones removed', zn)
    # vias left with no pad, track or pour of their net nearby are removed by motif_finish.py unstub


def rip_under(b, ref, clear=.3):
    """Tracks and vias of other nets that the new part's pads would touch: surface pads on F.Cu, the shell's
    plated legs on every layer. Ground copper stays (the shell is ground). Returns the nets to route again."""
    f = b.FindFootprintByReference(ref); shapes = []
    for p in f.Pads():
        s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE); o = s.Outline(0)
        g = Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]).buffer(clear)
        shapes.append((g, p.GetDrillSize().x > 0))
    ripped, n = set(), 0
    for t in list(b.GetTracks()):
        if t.GetNetname() == 'LOGIC_GND': continue
        if t.Type() == pcb.PCB_VIA_T:
            q = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
            hit = any(g.intersects(q) for g, _ in shapes)
        else:
            from shapely.geometry import LineString
            q = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
            hit = any(g.intersects(q) and (th or t.GetLayer() == pcb.F_Cu) for g, th in shapes)
        if hit: ripped.add(t.GetNetname()); b.RemoveNative(t); n += 1
    print('ripped under', ref, n, sorted(ripped)); return ripped


def add_part(c, b, ref, xyr, path):
    f = c.footprint(c.byref[ref])
    f.SetPosition(pcb.VECTOR2I(nm(xyr[0]), nm(xyr[1]))); f.SetOrientationDegrees(xyr[2])
    f.SetPath(pcb.KIID_PATH(path)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    b.Add(f); return f


def nets_from_contract(c, b):
    """Every pad takes the net the contract names (the module pins, the merged 3.3 V, the new receptacle)."""
    k = 0
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref not in c.byref: continue
        if f.GetValue() != c.byref[ref]['value']: f.SetValue(c.byref[ref]['value'])
        for p in f.Pads():
            if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH or not p.GetNumber(): continue
            row = c.pins.get((ref, p.GetNumber()))
            if row is None: continue
            net = row['net']
            if not net and not (ref in PLACE_NEW or ref in NEW_REFS or (ref, p.GetNumber()) in NEW_NC): continue
            if not net:
                net = c.nc_names.get((ref, p.GetNumber()), f'unconnected-({ref}-{row["pin_name"]}-Pad{p.GetNumber()})')
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net, max(b.GetNetsByNetcode().keys()) + 1))
            if p.GetNetname() != net:
                p.SetNet(b.FindNet(net)); p.SetPinFunction(row['pin_name'])
                p.SetPinType('passive' if row['net'] else 'no_connect'); k += 1
    print('pads renetted', k)


def board(c, root, meta):
    import free_spot as fs
    b = pcb.LoadBoard(str(REFB / 'logic.kicad_pcb'))
    strip(b)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    for old, new in RENAME.items():
        f = b.FindFootprintByReference(old); f.SetReference(new); f.SetPath(pcb.KIID_PATH(path(new)))
    for ref, xyr in PLACE_NEW.items(): add_part(c, b, ref, xyr, path(ref))
    nets_from_contract(c, b)
    ripped = rip_under(b, USBC)
    for ref, near in MOVED_NEAR.items():
        f = b.FindFootprintByReference(ref); f.SetPosition(pcb.VECTOR2I(nm(150), nm(150)))
        spot = fs.find(b, ref, near, reach=8)
        assert spot, ref
        fs.move(b, ref, spot); MOVED[ref] = spot; print('placed', ref, spot)
    def pos(rows):
        for r in rows:
            if r[0] in MOVED: r[1:4] = [f'{v:g}' for v in MOVED[r[0]]]
        return rows
    edit_csv(SRC / 'positions.csv', pos); edit_csv(OUT / 'positions.csv', pos)
    (WORK / 'ripped.txt').write_text('\n'.join(sorted(ripped)) + '\n')
    # the old S3 net and the LiPo nets leave the board's net list with their copper
    b.BuildConnectivity(); pcb.ZONE_FILLER(b).Fill(b.Zones())
    WORK.mkdir(exist_ok=True)
    pcb.SaveBoard(str(WORK / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):
        shutil.copy2(REFB / name, WORK / name)
    for name in ('fp-lib-table',):
        if (OUT / name).exists(): shutil.copy2(OUT / name, WORK / name)
    if not (WORK / 'lib.pretty').exists(): shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    from common import overlaps
    print('courtyard overlaps', [o for o in overlaps(b) if any(r in (USBC, *MOVED) for r in o)])


def main():
    backup(); sources()
    c, root, meta = regenerate_schematic()
    board(c, root, meta)


if __name__ == '__main__':
    main()
