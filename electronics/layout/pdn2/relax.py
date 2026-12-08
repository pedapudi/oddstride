#!/usr/bin/env python3
"""PDN2 relaxations (2026-12-07): two 0.1 % Extended types become Basic 1 % parts. Values and part numbers only, on
the same 0603 lands: no footprint, net or copper changes.

Owner (2026-12-07): "Merged precision resistor and current limit resistor: reassess. are you overengineering?
accept the PDN2 power budget."

ilim  R_BUCK_ILIM 665 ohm 0.1 % (C861514) -> 680 ohm 1 % (C23228, Basic). The LM5146 ILIM source is +-10 %, so a
      0.1 % resistor buys little: 12.51 A minimum average limit at 30 V (D107 needs 12.5 A); first-pulse peak 29.0 A on
      the estimated hot curve, against its 31.2 A hot 20 % inductance-drop point. Clock stays 239.8 kHz.
stop  R_STOP_REF 6.9k 0.1 % (C861541) -> 5.1k 1 % (C23186, Basic) over the 28k 0.1 % R_STOP_GND; R_OVP_OV_B stays
      28k 0.1 % (the C705756 type, also on R_BUCK_FB_T and R_STOP_GND). OV trip 12.89-14.01 V: above regulation,
      ripple and the full-load release (12.81 V), and low enough that a regulation fault held just under the trip
      keeps LM5146 VCC (fed from the protected rail) under its 14 V maximum. Battery UVLO 27.16 V on, 25.91 V off
      nominal. A first version on this branch fitted 7.5k over 28k with R_OVP_OV_B at 24k 1 % (trip 13.41-15.24 V);
      the held-fault case replaced it.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/relax.py ilim|stop
Replaced sources go to pdn2/superseded/before-relax/, replaced outputs to tools/out/pdn2/superseded/before-relax/.
DRC with schematic parity after the zone refill goes to tools/out/pdn2/relax/drc-<item>.json.
"""
import csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, dump, pcb
from gen import schematic

ILIM = ('Valley limit (2026-12-07: Basic 1 %, was 665 ohm 0.1 % C861514): 12.51 A minimum average at 30 V and '
        '239.8 kHz with 1 %, 100 ppm/K to 125 C and the 1 % + 0.05 ohm load-life change; the LM5146 ILIM source '
        'is +-10 %, so 0.1 % bought little. First-pulse peak 29.0 A on the estimated hot curve, under its 31.2 A '
        'hot 20 % drop point. ')
STOP = ('Comparator threshold divider (2026-12-07: 5.1k 1 % Basic over the 28k 0.1 %, was 6.9k 0.1 % C861541): '
        '2.12 V nominal, 2.145 V at most (LM2903B VCC - 2.0 V = 2.15 V at the 4.15 V lowest supply), from the LM4040A, '
        'for the output overvoltage trip (12.89-14.01 V) and the battery UVLO (27.16 V on, 25.91 V off nominal). ')
CHANGES = {
    'ilim': {
        'R_BUCK_ILIM': dict(value='680ohm 1%', mpn='0603WAF6800T5E', lcsc='C23228', **{'class': 'Basic'}, notes=ILIM +
            'Fallback: RC0603FR-07680RL (C112310, same value, size, tolerance and TCR; drop-in)'),
    },
    'stop': {
        'R_STOP_REF': dict(value='5.1kohm 1%', mpn='0603WAF5101T5E', lcsc='C23186', **{'class': 'Basic'}, notes=STOP +
            'Fallback: RC0603FR-075K1L (C105580, same value, size, tolerance and TCR; drop-in)'),
        'R_OVP_OV_B': dict(value='28kohm 0.1%', mpn='RT0603BRD0728KL', lcsc='C705756', **{'class': 'Extended'}, notes=
            'same type as R_BUCK_FB_T and R_STOP_GND; with 150k over it and the 2.12 V threshold, trip 12.89-14.01 V, '
            '13.44 V nominal. Kept 0.1 % (2026-12-07): with 1 % the window is too wide to sit both above a full-load '
            'release and under the LM5146 VCC limit in a held regulation fault. Fallback: AT0603BRD0728KL (C855763, same '
            '0.1 % 25 ppm 0603)'),
        'R_STOP_GND': dict(notes=STOP + 'Same type as R_BUCK_FB_T and R_OVP_OV_B (0.1 %, kept). Fallback: AT0603BRD0728KL '
            '(C855763, same 0.1 % 25 ppm 0603)'),
    },
}
SRC = E / 'pdn2'; OUT = E / 'tools/out/pdn2'; NAME = 'pdn2'


def backup(paths, keep):
    keep.mkdir(parents=True, exist_ok=True)
    for p in paths:
        if p.exists() and not (keep / p.name).exists(): shutil.copy2(p, keep / p.name)


def main(item):
    ch = CHANGES[item]
    backup([SRC / n for n in ('parts.csv', 'verify.py', 'buck_analysis.py', 'buck_loop.py', 'power_sequence.py',
                              'CHANGES.md', 'DECISIONS.md')], SRC / 'superseded/before-relax')
    backup([OUT / f'{NAME}.kicad_pcb', *OUT.glob('*.kicad_sch'), OUT / 'schematic.net', OUT / 'nc-map.json',
            OUT / 'schematic-check.json', OUT / 'manifest.json'], OUT / 'superseded/before-relax')
    path = SRC / 'parts.csv'
    rows = list(csv.DictReader(path.open(newline=''))); head = list(rows[0].keys())
    for r in rows:
        if r['ref'] in ch: r.update(ch[r['ref']])
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(SRC); schematic(c)                 # writes the sheets, schematic.net and its check into tools/out/pdn2
    b = pcb.LoadBoard(str(OUT / f'{NAME}.kicad_pcb'))
    for ref, v in ch.items():
        if 'value' in v: b.FindFootprintByReference(ref).SetValue(v['value'])
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(OUT / f'{NAME}.kicad_pcb'), b)
    m = json.loads(c.manifest.read_text()); c2 = Contract(SRC)
    m.update(inputs=c2.input_hashes(), parts=len(c2.parts), pins=len(c2.pins), nets=len(c2.nets)); dump(c2.manifest, m)
    work = OUT / 'relax'; work.mkdir(exist_ok=True); report = work / f'drc-{item}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(OUT / f'{NAME}.kicad_pcb')], check=True, capture_output=True)
    rep = json.loads(report.read_text())
    s = (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
         len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))
    print(item, 'changed', sorted(ch), 'DRC errors %d, unconnected %d, parity %d, warnings %d' % s)


if __name__ == '__main__':
    main(sys.argv[1])
