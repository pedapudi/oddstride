#!/usr/bin/env python3
"""Remove F_LIPO; the protected cell's own protection circuit limits the backup line (owner, 2026-12-05).

Owner: "i think you should remove the fuse or use a basic catalog efuse." The coordinator chose removal.
The cell's protection circuit becomes the overcurrent and short-circuit protection, so the cell must be a
protected 1S cell whose overcurrent cut-out is at or below the line's physical bound (see airflow.md, F_LIPO
removal): GH4 J_LIPO pair 2.0 A at <= 55 C, 1.84 A at the 59.5 C hot site; VBAT-bus copper 1.99 A -> 1.8 A.

Board: F_LIPO (1812 at 31.40, 108.74, 270 deg) is deleted. Net LIPO_IN joins LIPO_UPS_VBAT_BUS:
  J_LIPO pins 1-2 move to LIPO_UPS_VBAT_BUS;
  the F.Cu LIPO_IN band (24.85-32.9, 106.27-107.3) becomes VBAT bus and extends down to y 108.2 over the
  vacated 1812 site (x 29.4-32.9), overlapping the old F_LIPO pad-2 patch (29.4-33.8, 107.75-111.4, kept with
  its own clearance to TP_TAP_5V); that patch, the B.Cu patch and its three vias to In3/B.Cu stay.
Sources: logic/parts.csv, netlist.csv, positions.csv, switch_ratings.csv, netclasses.csv; power_check.py cases.
The schematic is regenerated with gen.schematic. Rerunnable: starts from layout/logic/ref/pre-f-lipo-removal/.

usage (from electronics/): tools/.venv/bin/python layout/logic/remove_f_lipo.py
"""
import csv, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, nm, mm, hashfile
from gen import schematic

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = HERE / 'ref/pre-f-lipo-removal'
WORK = OUT / 'f-lipo-removal-work'
SOURCES = ('parts.csv', 'netlist.csv', 'positions.csv', 'switch_ratings.csv', 'netclasses.csv', 'power_check.py',
           'placement_notes.md')
J, FU, OLD, BUS = 'J_LIPO_UPS_BACKUP', 'F_LIPO', 'LIPO_IN', 'LIPO_UPS_VBAT_BUS'
CUTOUT = 1.95          # A, copper check current (VBAT-bus copper bound 1.99 A); the cell requirement is <= 1.8 A:
                       # GH4 pair at the 59.5 C J_LIPO site (35 C inlet, 3 m/s): 2 x sqrt((85 - 59.5)/30) = 1.84 A


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'logic.kicad_pcb').exists():
        for name in SOURCES:
            shutil.copy2(SRC / name, REF / name)
        for name in ('logic.kicad_pcb', 'logic.kicad_pro', 'logic.kicad_dru', 'positions.csv'):
            shutil.copy2(OUT / name, REF / ('out-positions.csv' if name == 'positions.csv' else name))
    for name in SOURCES:
        shutil.copy2(REF / name, SRC / name)


def edit_csv(path, fn):
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    with path.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(fn(rows))


def sources():
    def parts(rows):
        out = [r for r in rows if r[0] != FU]
        for r in out:
            if r[0] == J:
                r[8] = ('Pins 1-2 VBAT, pins 3-4 GND: two 1 A contacts per pole (2 A). No board fuse: protected 1S cell '
                        'only, overcurrent cut-out <= 1.8 A at its maximum tolerance and >= 0.75 A at its minimum, '
                        'short-circuit cut-out within 1 ms.')
        return out
    def netlist(rows):
        out = [r for r in rows if r[0] != FU]
        for r in out:
            if r[0] == J and r[3] == OLD:
                r[3] = BUS
        return out
    def ratings(rows):
        out = [r for r in rows if r[0] != FU]
        for r in out:
            if r[0] == J:
                r[3] = 'Protected 1S LiPo; 1-2 VBAT, 3-4 GND; no board fuse'
                r[5] = '1.8'; r[6] = 'cell protection overcurrent cut-out, maximum (GH4 pair at the 59.5 C site)'
        return out
    def netclasses(rows):
        for r in rows:
            if r[0] == 'P5V_AUX':
                r[1] = ' '.join(n for n in r[1].split() if n != OLD)
        return rows
    edit_csv(SRC / 'parts.csv', parts); edit_csv(SRC / 'netlist.csv', netlist)
    edit_csv(SRC / 'positions.csv', lambda rows: [r for r in rows if r[0] != FU])
    edit_csv(OUT / 'positions.csv', lambda rows: [r for r in rows if r[0] != FU])
    edit_csv(SRC / 'switch_ratings.csv', ratings); edit_csv(SRC / 'netclasses.csv', netclasses)
    pc = SRC / 'power_check.py'; s = pc.read_text()
    old = s[s.index(" ('backup battery in',"):s.index(" ('bank 1 switch node',")]
    s = s.replace(old, f" ('backup battery', '{BUS}', '{J}:1,2', {{'POGO_SUP_VBAT:1': .60}}),\n"
                       f" ('backup battery, cell cut-out', '{BUS}', '{J}:1,2', {{'POGO_SUP_VBAT:1': LIPO_CUTOUT}}, 'fault'),\n")
    s = s.replace('LIPO_TRIP = 1.95  # Orin eFuse, 5 V eFuses, RGB and battery PTC thresholds',
                  'LIPO_CUTOUT = 1.95  # Orin eFuse, 5 V eFuses, RGB PTC; LiPo copper check, above the 1.8 A protected-cell cut-out (no board fuse)')
    s = s.replace("('LiPo return, PTC trip', 'LOGIC_GND', 'J_LIPO_UPS_BACKUP:3,4', {'U_XIAO_SUP_5:13': LIPO_TRIP}",
                  "('LiPo return, cell cut-out', 'LOGIC_GND', 'J_LIPO_UPS_BACKUP:3,4', {'U_XIAO_SUP_5:13': LIPO_CUTOUT}")
    assert 'LIPO_TRIP' not in s and 'F_LIPO' not in s
    pc.write_text(s)
    pn = SRC / 'placement_notes.md'
    pn.write_text(pn.read_text().replace('and F_LIPO is Littelfuse 1812L110/16DR.',
                                         'and the board has no LiPo fuse: the protected cell limits the line (F_LIPO removed).'))


def regenerate_schematic():
    c = Contract(SRC)
    WORK.mkdir(exist_ok=True)
    c.out = WORK
    schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    return c


def set_outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts:
        o.Append(nm(x), nm(y))


def board():
    b = pcb.LoadBoard(str(REF / 'logic.kicad_pcb'))
    bus = b.FindNet(BUS)
    b.RemoveNative(b.FindFootprintByReference(FU))
    for p in b.FindFootprintByReference(J).Pads():
        if p.GetNetname() == OLD:
            p.SetNet(bus)
    band = patch = None
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(pcb.F_Cu):
            continue
        bb = z.GetBoundingBox(); x0, y0 = mm(bb.GetX()), mm(bb.GetY())
        if z.GetNetname() == OLD:
            band = z
        elif z.GetNetname() == BUS and abs(x0 - 29.4) < .05 and abs(y0 - 107.75) < .05:
            patch = z
    assert band and patch and not any(t.GetNetname() == OLD for t in b.GetTracks())
    band.SetNet(bus); band.SetZoneName(f'{BUS} pad connection')
    set_outline(band, [(24.85, 106.27), (32.9, 106.27), (32.9, 108.2), (29.4, 108.2), (29.4, 107.3), (24.85, 107.3)])
    assert not any(p.GetNetname() == OLD for f in b.GetFootprints() for p in f.Pads())
    b.BuildConnectivity()
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(OUT / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):             # SaveBoard rewrites the project file
        shutil.copy2(REF / name, OUT / name)


def main():
    backup(); sources()
    c = regenerate_schematic()
    board()
    m = json.loads((OUT / 'manifest.json').read_text())
    m['inputs'] = c.input_hashes()
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('board', hashfile(OUT / 'logic.kicad_pcb')[:12])


if __name__ == '__main__':
    main()
