#!/usr/bin/env python3
"""Add a TMP1075 board-temperature sensor on PDN_I2C for fan control; rerunnable.

Owner request (2026-12-05): the supervisor reads this board's temperature and sets the fan speed
through the MAX31790. Part: TMP1075DGKR (C2864807), the part already fitted on pdn as U_PDN_TEMP,
with a 100 nF X7R bypass (C14663, Basic).

Address. The supervisor bus (logic, pdn through U_LINK_I2C, pdn2) holds 0x20, 0x21, 0x22, 0x2E,
0x3C, 0x40 and 0x48 (pdn U_PDN_TEMP, A2 = A1 = A0 = GND). TMP1075 address = 1001 A2 A1 A0 (SLVSE91,
pins 5 A2, 6 A1, 7 A0). A1 at V+ and A2 = A0 = GND gives 0x4A, which is free; with only the middle
pin high the address does not depend on which end pin a reader takes as the low bit.

ALERT (pin 3, open drain) is left unconnected. U_USB_IOX P4-P7 have no internal pull-up, so using
one as the alert input would need an added resistor; the supervisor polls the temperature instead.

Placement. The sensor and its bypass sit on the ground pour north of the buck input bank,
x 42.8 mm, about 15 mm from the high-side MOSFET. The pour joins the In1 ground plane that spreads
the buck heat. A spot south of the low-side switch was rejected: its I2C would have to cross the
switch node and the gate routes. Here the bus joins at U_USB_IOX, 5 mm north.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/board_temp.py
"""
import csv, json, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'pdn2')]
from common import Contract, pcb, hashfile, electrical_pad
from gen import schematic
import route

SRC = E / 'pdn2'
OUT = E / 'tools/out/pdn2'
REF = HERE / 'ref-before-temp'
WORK = OUT / 'temp-work'
SRC_FILES = ('parts.csv', 'netlist.csv')
LAYOUT_FILES = ('positions.csv',)
OUT_FILES = ('pdn2.kicad_pcb', 'pdn2.kicad_pro', 'pdn2.kicad_dru', 'manifest.json', 'positions.csv', 'nc-map.json')
FP = 'VSSOP-8_3x3mm_P0.65mm_DGK.kicad_mod'
mm, nm = pcb.ToMM, pcb.FromMM

SENSOR = ('U_BUCK_TEMP', 42.8, 33.9, -90.0)   # pins 1-4 face north (toward the bus), 5-8 south
BYPASS = ('C_BUCK_TEMP', 45.4, 35.4, 90.0)    # pad 1 (+3V3_TELEM) south beside pin 8, pad 2 on the ground pour
PARTS = [
    dict(ref='U_BUCK_TEMP', value='TMP1075 board temperature', mpn='TMP1075DGKR', lcsc='C2864807',
         footprint='board:VSSOP-8_3x3mm_P0.65mm_DGK', subsystem='FANS', populate='1', **{'class': 'Extended'},
         notes='Address 0x4A (A1 at 3.3 V, A2 and A0 at GND). Senses the ground pour north of the buck input bank for fan control. ALERT open.'),
    dict(ref='C_BUCK_TEMP', value='100nF 50V X7R', mpn='CC0603KRX7R9BB104', lcsc='C14663',
         footprint='Capacitor_SMD:C_0603_1608Metric', subsystem='FANS', populate='1', **{'class': 'Basic'}, notes=''),
]
PINS = [('U_BUCK_TEMP', '1', 'SDA', 'PDN_I2C_SDA'), ('U_BUCK_TEMP', '2', 'SCL', 'PDN_I2C_SCL'),
        ('U_BUCK_TEMP', '3', 'ALERT', ''), ('U_BUCK_TEMP', '4', 'GND', 'GND'),
        ('U_BUCK_TEMP', '5', 'A2', 'GND'), ('U_BUCK_TEMP', '6', 'A1', '+3V3_TELEM'),
        ('U_BUCK_TEMP', '7', 'A0', 'GND'), ('U_BUCK_TEMP', '8', 'V+', '+3V3_TELEM'),
        ('C_BUCK_TEMP', '1', '1', '+3V3_TELEM'), ('C_BUCK_TEMP', '2', '2', 'GND')]
NEW = {p['ref'] for p in PARTS}


def rcsv(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def wcsv(path, rows, fields):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'pdn2.kicad_pcb').exists():
        for n in SRC_FILES: shutil.copy2(SRC / n, REF / n)
        for n in LAYOUT_FILES: shutil.copy2(HERE / n, REF / ('layout-' + n))
        for n in OUT_FILES: shutil.copy2(OUT / n, REF / n)
    for n in SRC_FILES: shutil.copy2(REF / n, SRC / n)
    for n in LAYOUT_FILES: shutil.copy2(REF / ('layout-' + n), HERE / n)
    shutil.copy2(REF / 'positions.csv', OUT / 'positions.csv')


def sources():
    parts = rcsv(SRC / 'parts.csv'); fields = list(parts[0])
    wcsv(SRC / 'parts.csv', [r for r in parts if r['ref'] not in NEW] + PARTS, fields)
    net = rcsv(SRC / 'netlist.csv'); nf = list(net[0])
    rows = [r for r in net if r['ref'] not in NEW]
    rows += [dict(ref=r, pad=p, pin_name=n, net=s) for r, p, n, s in PINS]
    wcsv(SRC / 'netlist.csv', rows, nf)
    for path in (HERE / 'positions.csv', OUT / 'positions.csv'):
        pos = [r for r in rcsv(path) if r['ref'] not in NEW]
        pos += [dict(ref=r, x=x, y=y, rotation=a, side='top') for r, x, y, a in (SENSOR, BYPASS)]
        wcsv(path, pos, ['ref', 'x', 'y', 'rotation', 'side'])
    for d in (SRC / 'lib.pretty', OUT / 'lib.pretty'):
        shutil.copy2(E / 'pdn/lib.pretty' / FP, d / FP)


def drc(path, tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(path)], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def fill(b):
    pcb.ZONE_FILLER(b).Fill(b.Zones())


def project(tmp):
    for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, WORK / n)


def main():
    backup(); sources()
    c = Contract(SRC); WORK.mkdir(exist_ok=True); c.out = WORK
    root, meta = schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    for p in OUT.glob('sheet_*.kicad_sch'):
        if not (WORK / p.name).exists(): p.unlink()

    b = pcb.LoadBoard(str(REF / 'pdn2.kicad_pcb'))
    for ref, x, y, rot in (SENSOR, BYPASS):
        f = c.footprint(c.byref[ref]); b.Add(f)
        f.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); f.SetOrientationDegrees(rot)
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
    # Every footprint: schematic path and pad nets from the regenerated contract, as gen.py assigns them.
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref not in c.byref: continue
        m = meta[ref]; f.SetPath(pcb.KIID_PATH('/' + root + '/' + m['sheet'] + '/' + m['uuid']))
        if f.GetValue() != c.byref[ref]['value']: f.SetValue(c.byref[ref]['value'])
        counts = {}
        for p in f.Pads(): counts[p.GetNumber()] = counts.get(p.GetNumber(), 0) + 1
        seen = {}
        for p in f.Pads():
            if not electrical_pad(p): continue
            row = c.pins[ref, p.GetNumber()]; net = row['net']
            if not net:
                k = p.GetNumber(); seen[k] = seen.get(k, 0) + 1
                net = c.nc_names[(ref, k)] + (f'_{seen[k]}' if counts[k] > 1 else '')
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net))
            if p.GetNetname() != net: p.SetNet(b.FindNet(net))
            p.SetPinFunction(row['pin_name'])
    fill(b)
    tmp = WORK / 'pdn2.kicad_pcb'; pcb.SaveBoard(str(tmp), b); project(tmp)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    rep = drc(tmp, 'placed'); print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep))
    if rep['unconnected_items']:
        # One finisher pass joins only the new pads to their nets with the board's own router.
        b = pcb.LoadBoard(str(tmp)); c.out = OUT
        eng = route.Engine(c, b); added = []
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 300, added); eng.close()
        print('finisher added', len(added), 'items; failed', failed)
        fill(b); pcb.SaveBoard(str(tmp), b); project(tmp)
    rep = drc(tmp, 'final')
    print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep))
    shutil.copy2(tmp, OUT / 'pdn2.kicad_pcb')
    for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, OUT / n)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'routing-drc.json')
    m = json.loads((OUT / 'manifest.json').read_text()); m['inputs'] = c.input_hashes()
    m['parts'] = len(c.parts); m['nets'] = len(c.nets); m['pins'] = len(c.pins)
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('board', hashfile(OUT / 'pdn2.kicad_pcb')[:12])


if __name__ == '__main__':
    main()
