#!/usr/bin/env python3
"""J_LIPO becomes a GH4 with two contacts per pole; F_LIPO becomes Littelfuse 1812L110/16DR (L55 revisit, 2026-12-05).

Why: any PTC that holds the 0.594 A backup burst at the 74 C site trips at >= 1.19 A, above one GH contact's
1 A rating. Two contacts per pole (2 A) carry the PTC's no-trip band at every board temperature the LiPo
works at (see layout/logic/airflow.md). 1812L110/16 over BSMD1812-110-33V: same 1.1 A hold, but Itrip/Ihold
1.77 instead of 2.0 (1.95 A trip at 20 C) and a flatter rerating (0.675 A at the 74 C site vs 0.624 A). Its
1.95 A passes the VBAT-bus copper check (In3 rise, via current); the BHFUSE 2.2 A trip does not.

Geometry (board mm): the GH4 needs 9.5 mm along its pin row. Rotated 180 deg it fits between TP_TAP_3V3 and
F_LIPO once F_LIPO turns to 270 deg; the buck capacitors above and the board edge below stay where they are.
  J_LIPO  GH4 at (24.45, 108.59), 180 deg: pins 1-2 VBAT (x 26.3, 25.1), 3-4 GND (x 23.8, 22.6), row at y 106.64
  F_LIPO  1812 at (31.40, 108.74), 270 deg: pad 1 (LIPO_IN) at y 106.60, pad 2 (VBAT bus) at y 110.88
Copper: the LIPO_IN pad-connection zone joins pins 1-2 to F_LIPO pad 1; the old J_LIPO ground patch and its two
vias are replaced by a GND patch over pins 3-4 with three 0.88 mm vias to the In1/In4 ground planes; two VBAT-bus
vias that would sit under the new F_LIPO pad 1 move into the VBAT-bus patch around pad 2.

Sources edited: logic/parts.csv, netlist.csv, positions.csv, switch_ratings.csv. The schematic is regenerated
with gen.schematic. Rerunnable: it starts from the saved pre-change copies in layout/logic/ref/pre-lipo-gh4/.

usage (from electronics/): tools/.venv/bin/python layout/logic/lipo_gh4.py
"""
import csv, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, vec, nm, mm, hashfile
from gen import schematic

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = HERE / 'ref/pre-lipo-gh4'
WORK = OUT / 'lipo-gh4-work'
SOURCES = ('parts.csv', 'netlist.csv', 'positions.csv', 'switch_ratings.csv')
GH4 = 'Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical'
J, FU = 'J_LIPO_UPS_BACKUP', 'F_LIPO'
J_AT, F_AT = (24.45, 108.59, 180.0), (31.40, 108.74, 270.0)


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'logic.kicad_pcb').exists():
        for name in SOURCES:
            shutil.copy2(SRC / name, REF / name)
        shutil.copy2(OUT / 'logic.kicad_pcb', REF / 'logic.kicad_pcb')
        for name in ('logic.kicad_pro', 'logic.kicad_dru'):         # load with the project rules (zone fill)
            shutil.copy2(OUT / name, REF / name)
    for name in SOURCES:
        shutil.copy2(REF / name, SRC / name)


def edit_csv(name, fn):
    path = SRC / name
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    rows = fn(rows)
    with path.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(rows)


def sources():
    def parts(rows):
        for r in rows:
            if r[0] == J:
                r[1:6] = ['JST GH4 vertical', 'BM04B-GHS-TBT(LF)(SN)', 'C161692', GH4, r[5]]
                r[8] = 'Pins 1-2 VBAT, pins 3-4 GND: two 1 A contacts per pole (2 A). Protected 1S cell only.'
            if r[0] == FU:
                r[1:4] = ['PTC 1.1 A hold 16 V', '1812L110/16DR', 'C142746']
                r[8] = 'Littelfuse 1812L: 1.1 A hold, 1.95 A trip at 20 C; holds 0.675 A at the 74 C cooled site.'
        return rows
    def netlist(rows):
        out = [r for r in rows if r[0] != J]
        at = next(i for i, r in enumerate(out) if r[0] == FU) + 2
        new = [[J, '1', 'VBAT', 'LIPO_IN'], [J, '2', 'VBAT', 'LIPO_IN'], [J, '3', 'GND', 'LOGIC_GND'],
               [J, '4', 'GND', 'LOGIC_GND'], [J, 'MP', 'MP', 'LOGIC_GND']]
        return out[:at] + new + out[at:]
    def positions(rows):
        for r in rows:
            if r[0] == J:
                r[1:4] = [f'{J_AT[0]}', f'{J_AT[1]}', f'{J_AT[2]:g}']
            if r[0] == FU:
                r[1:4] = [f'{F_AT[0]}', f'{F_AT[1]}', f'{F_AT[2]:g}']
        return rows
    def ratings(rows):
        for r in rows:
            if r[0] == FU:
                r[2] = '1812L110/16DR'; r[5] = '1.95'; r[6] = 'PTC trip threshold at 20 C'; r[8] = '.675'
                r[9] = '16'; r[10] = 'hold current at 74 C (cooled site)'
                r[11] = f'{.675/.40:.3f}'; r[14] = 'Littelfuse 1812L datasheet: 1.10 A at 20 C, 0.71 A at 70 C, 0.58 A at 85 C; 1.95 A trip'
            if r[0] == J:
                r[2] = 'BM04B-GHS-TBT(LF)(SN)'; r[3] = 'Protected 1S LiPo; 1-2 VBAT, 3-4 GND'
                r[6] = 'PTC trip threshold at 20 C'; r[5] = '1.95'; r[8] = '2'; r[10] = '1 A per contact, two per pole'
                r[11] = f'{2/.5:.1f}'
        return rows
    pc = (E / 'logic/power_check.py'); src = (REF / 'power_check.py').read_text()     # trip and pin sets
    src = src.replace('LIPO_TRIP = 1.5', 'LIPO_TRIP = 1.95').replace("'J_LIPO_UPS_BACKUP:1', {", "'J_LIPO_UPS_BACKUP:1,2', {")
    pc.write_text(src.replace("'LOGIC_GND', 'J_LIPO_UPS_BACKUP:2', ", "'LOGIC_GND', 'J_LIPO_UPS_BACKUP:3,4', "))
    edit_csv('parts.csv', parts); edit_csv('netlist.csv', netlist)
    edit_csv('positions.csv', positions); edit_csv('switch_ratings.csv', ratings)


def regenerate_schematic():
    c = Contract(SRC)
    WORK.mkdir(exist_ok=True)
    c.out = WORK
    schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    return c


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def set_outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts:
        o.Append(nm(x), nm(y))


def new_zone(b, template, net, layer, pts, name, prio):
    z = pcb.ZONE(b); z.SetNet(b.FindNet(net)); z.SetLayer(layer)
    for k in ('SetPadConnection', 'SetMinThickness', 'SetLocalClearance', 'SetThermalReliefGap', 'SetThermalReliefSpokeWidth'):
        getattr(z, k)(getattr(template, k.replace('Set', 'Get'))())
    z.SetZoneName(name); z.SetAssignedPriority(prio); set_outline(z, pts); b.Add(z)
    return z


def via(b, net, x, y, drill, dia):
    v = pcb.PCB_VIA(b); v.SetPosition(vec(x, y)); v.SetDrill(nm(drill)); v.SetWidth(nm(dia))
    v.SetNet(b.FindNet(net)); b.Add(v)


def board(c):
    b = pcb.LoadBoard(str(REF / 'logic.kicad_pcb'))
    old = b.FindFootprintByReference(J)
    fp = c.footprint(c.byref[J])
    fp.SetPath(old.GetPath()); fp.SetAttributes(old.GetAttributes())
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    b.RemoveNative(old); b.Add(fp)
    fp.SetPosition(vec(*J_AT[:2])); fp.SetOrientationDegrees(J_AT[2])
    for p in fp.Pads():
        p.SetNet(b.FindNet(c.pins[(J, p.GetNumber())]['net']))
    f = b.FindFootprintByReference(FU)
    f.SetPosition(vec(*F_AT[:2])); f.SetOrientationDegrees(F_AT[2]); f.SetValue('PTC 1.1 A hold 16 V')
    pads = {p.GetNumber(): (mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in f.Pads()}
    assert pads['1'][1] < pads['2'][1], pads          # pad 1 (LIPO_IN) faces the connector pins

    gone = {('LOGIC_GND', 24.4, 106.0), ('LOGIC_GND', 26.0, 106.0),
            ('LIPO_UPS_VBAT_BUS', 31.0, 106.6), ('LIPO_UPS_VBAT_BUS', 32.62, 106.5)}
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_VIA_T:
            key = (t.GetNetname(), round(mm(t.GetPosition().x), 1), round(mm(t.GetPosition().y), 1))
            if any(key[0] == n and abs(key[1] - x) < .06 and abs(key[2] - y) < .06 for n, x, y in gone):
                b.RemoveNative(t)
    for z in list(b.Zones()):
        if z.GetIsRuleArea():
            continue
        bb = z.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())
        n = z.GetNetname()
        if n == 'LIPO_IN' and y0 > 104:                                   # pad-connection band, J_LIPO to F_LIPO
            set_outline(z, rect(24.85, 106.27, 32.9, 107.3))   # clear of the +5V_SYS via row at y 105.17
        elif n == 'LIPO_UPS_VBAT_BUS' and abs(x0 - 30.75) < .05 and abs(y0 - 106.05) < .05:
            set_outline(z, rect(29.4, 107.75, 33.8, 111.4))               # F.Cu and B.Cu patch around pad 2
        elif n == 'LOGIC_GND' and abs(x0 - 23.65) < .05 and abs(y0 - 105.2) < .05:
            if z.IsOnLayer(pcb.B_Cu):                                     # the new vias land on In1/In4 ground
                b.RemoveNative(z)
            else:                                                         # pins 3-4, both MP tabs, two vias
                set_outline(z, [(23.1, 105.55), (24.25, 105.55), (24.25, 107.75), (28.7, 107.75),
                                (28.7, 111.45), (20.2, 111.45), (20.2, 107.75), (23.1, 107.75)])
    t = pcb.PCB_TRACK(b); t.SetStart(vec(22.575, 107.2)); t.SetEnd(vec(22.575, 108.4)); t.SetWidth(nm(.5))
    t.SetLayer(pcb.F_Cu); t.SetNet(b.FindNet('LOGIC_GND')); b.Add(t)   # pin 4 lies beside the +12V patch
    for x in (21.9, 23.3, 24.7):                                          # 1.95 A trip return: 0.65 A per via
        via(b, 'LOGIC_GND', x, 109.2, .88, 1.24)
    via(b, 'LIPO_UPS_VBAT_BUS', 30.95, 108.45, .95, 1.31); via(b, 'LIPO_UPS_VBAT_BUS', 32.15, 108.95, .95, 1.31)
    for d in b.GetDrawings():                                             # the 'BAT' legend moves under the plug
        if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'BAT' and abs(mm(d.GetPosition().y) - 107) < 1:
            d.SetLayer(pcb.B_SilkS); d.SetMirrored(True); d.SetPosition(vec(24.45, 109.6))
    b.BuildConnectivity()
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(OUT / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):             # SaveBoard rewrites the project file
        shutil.copy2(REF / name, OUT / name)


def main():
    backup(); sources()
    c = regenerate_schematic()
    board(c)
    m = json.loads((OUT / 'manifest.json').read_text())
    m['inputs'] = c.input_hashes()
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('board', hashfile(OUT / 'logic.kicad_pcb')[:12])


if __name__ == '__main__':
    main()
