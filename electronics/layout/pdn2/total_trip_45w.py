#!/usr/bin/env python3
"""Lower the USB-C total-current shed by the Jetson current freed by the 45 W cap (owner, 2026-12-05); rerunnable.

Owner: "orin nano / orin nx. cap at 45W." The logic board's Orin eFuse maximum falls from 7.02 A to 5.04 A
(layout/logic/orin_45w.py, 1470 ohm). D84's guaranteed 12 V load becomes 5.61 + 5.04 + 2 x 2 = 14.65 A (was 16.63).
The shed (pdn2/protection.py thresholds(), all tolerance corners) must keep:
  trip low corner >= guaranteed + 0.033 A (protected gate bias)        -> 14.683 A
  hysteresis >= USB-C limiter maximum (TPS25970A, 1038.3 ohm)           -> 5.971 A
Two resistors change, both to Basic parts (JLC, 2026-12-05):
  R_TOTAL_GND 14k (C22803, Extended) -> 8.2k 1 % 0603WAF8201T5E C25981 (Basic, 464,342 in stock)
  R_TOTAL_HYS 11k (C25950, Extended) -> 5.6k 1 % 0603WAF5601T5E C23189 (Basic, 726,648 in stock)
Result: trip 14.75-16.17 A (was 16.67-18.17), rearm 5.89-8.43 A, hysteresis >= 7.04 A.
The ideal 39 W (3.27 A) cut assumes 3.75 A of Jetson load; the guaranteed load must use the eFuse maximum
(5.04 A), so the shed can drop by 1.98 A (23.8 W) and keep D84's guarantee.

Edits: pdn2/parts.csv; board value text; schematic regenerated; manifest inputs; the D84 load constants in
bay_thermal.py and d84_thermal.py (computers 12.63 -> 10.65 A, guaranteed 16.63 -> 14.65 A).
Start state saved in layout/pdn2/ref-before-45w/.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/total_trip_45w.py
"""
import csv, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'pdn2')]
from common import Contract, pcb, hashfile
from gen import schematic

SRC = E / 'pdn2'
OUT = E / 'tools/out/pdn2'
REF = HERE / 'ref-before-45w'
WORK = OUT / 'total-trip-45w-work'
SOURCES = {'parts.csv': SRC, 'bay_thermal.py': HERE, 'd84_thermal.py': HERE}
NEW = {'R_TOTAL_GND': ('8.2kohm 1%', '0603WAF8201T5E', 'C25981'),
       'R_TOTAL_HYS': ('5.6kohm 1%', '0603WAF5601T5E', 'C23189')}


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'pdn2.kicad_pcb').exists():
        for name, d in SOURCES.items():
            shutil.copy2(d / name, REF / name)
        for name in ('pdn2.kicad_pcb', 'pdn2.kicad_pro', 'pdn2.kicad_dru', 'manifest.json'):
            shutil.copy2(OUT / name, REF / name)
    for name, d in SOURCES.items():
        shutil.copy2(REF / name, d / name)


def replace(path, pairs):
    s = path.read_text()
    for a, b in pairs:
        assert a in s, (path.name, a)
        s = s.replace(a, b)
    path.write_text(s)


def sources():
    path = SRC / 'parts.csv'
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    for r in rows:
        if r[0] in NEW:
            r[1:4] = NEW[r[0]]; r[7] = 'Basic'
    with path.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(rows)
    replace(HERE / 'bay_thermal.py', [('GUARANTEED_LOAD = 16.63', 'GUARANTEED_LOAD = 14.65   # D84 with the 45 W Jetson cap: 5.61 + 5.04 + 4.00 A'),
                                      ('12.63,', '10.65,')])
    replace(HERE / 'd84_thermal.py', [("(42., 20., 12.63, 2., 3.37)", "(42., 20., 10.65, 2., 5.35)"),
                                      ("(58.8, 20., 12.63, 2., 3.37)", "(58.8, 20., 10.65, 2., 5.35)")])


def main():
    backup(); sources()
    c = Contract(SRC)
    WORK.mkdir(exist_ok=True)
    c.out = WORK
    schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    b = pcb.LoadBoard(str(REF / 'pdn2.kicad_pcb'))
    for ref, (value, _, _) in NEW.items():
        b.FindFootprintByReference(ref).SetValue(value)
    pcb.SaveBoard(str(OUT / 'pdn2.kicad_pcb'), b)
    for name in ('pdn2.kicad_pro', 'pdn2.kicad_dru'):               # SaveBoard rewrites the project file
        shutil.copy2(REF / name, OUT / name)
    m = json.loads((OUT / 'manifest.json').read_text())
    m['inputs'] = c.input_hashes()
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('board', hashfile(OUT / 'pdn2.kicad_pcb')[:12])


if __name__ == '__main__':
    main()
