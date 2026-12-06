#!/usr/bin/env python3
"""Backup line without a board fuse: commodity protected cell, bounded by the supervisor's own converter (2026-12-05).

Run after remove_f_lipo.py and orin_45w.py. Rerunnable from layout/logic/ref/pre-commodity-cell/.

Everything on LIPO_UPS_VBAT_BUS (netlist.csv): J_LIPO pins 1-2, C_SUP_VBAT (22 uF 0805 X5R), POGO_SUP_VBAT -> XIAO
ESP32-S3 BAT pad. Inside the XIAO (Seeed XIAO ESP32S3 Sense V1.51 schematic): BAT -> SGM40567 charger BAT pin, and
BAT -> Q1 power-path PMOS -> VIN of the SGM6029C 3.3 V buck (Q1 is off while VBUS is present).
  * SGM40567: charges the cell (<= ~0.11 A into it); no discharge load.
  * SGM6029C: the only discharge path. Battery current = high-side switch current, limited cycle by cycle at
    1.58 / 1.78 / 1.98 A (SG Micro SGM6029 datasheet, ILIMF, TJ = 25 C). In dropout (100 % duty, low cell) the
    average input equals that peak, so every overload on 3.3 V or beyond draws <= 1.98 A from the cell.
  * C_SUP_VBAT and the XIAO's VIN side (Q1, input capacitors, the buck's VIN pin) are not limited: a hard short there
    is caught by the cell's short-circuit protection.
Line limits: GH4 pair 2.0 A (1 A per contact, <= 85 C incl. self-heating, local air <= 55 C); VBAT-bus copper
1.99 A (power_check.py rule). The cell discharges only during backup (main pack out, Q1 on), when the board is at
bay air. So any downstream overload stays <= 1.98 A, inside both. A commodity protection board (DW01A-class detector, 8205A-class FETs,
over-current about 2.5-4 A, short circuit in well under 1 ms) is enough: the board needs no fuse and no special cell.

Edits: parts.csv and switch_ratings.csv J_LIPO rows; power_check.py checks the bus at 1.98 A; the BAT legend moves
to F.SilkS on the vacated F_LIPO site (placement_notes.md label and board text).

usage (from electronics/): tools/.venv/bin/python layout/logic/lipo_commodity_cell.py
"""
import csv, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, vec, mm, hashfile

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = HERE / 'ref/pre-commodity-cell'
SOURCES = ('parts.csv', 'switch_ratings.csv', 'power_check.py', 'placement_notes.md')
J = 'J_LIPO_UPS_BACKUP'
DOWNSTREAM = 1.98          # A, SGM6029C high-side switch current limit, maximum
NOTE = ('Pins 1-2 VBAT, pins 3-4 GND: two 1 A contacts per pole. No board fuse: any protected 1S LiPo '
        '(over-current cut-out <= 4 A, short-circuit cut-out <= 1 ms, >= 0.6 A continuous). Downstream overload is '
        'bounded at 1.98 A by the XIAO SGM6029 switch limit.')
LABEL = (31.6, 108.75)     # BAT legend centre, the vacated F_LIPO site


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'logic.kicad_pcb').exists():
        for name in SOURCES:
            shutil.copy2(SRC / name, REF / name)
        for name in ('logic.kicad_pcb', 'logic.kicad_pro', 'logic.kicad_dru'):
            shutil.copy2(OUT / name, REF / name)
    for name in SOURCES:
        shutil.copy2(REF / name, SRC / name)


def edit_csv(path, fn):
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    with path.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(fn(rows))


def replace(path, pairs):
    s = path.read_text()
    for a, b in pairs:
        assert a in s, (path.name, a)
        s = s.replace(a, b)
    path.write_text(s)


def sources():
    def parts(rows):
        for r in rows:
            if r[0] == J:
                r[8] = NOTE
        return rows
    def ratings(rows):
        for r in rows:
            if r[0] == J:
                r[3] = 'Protected 1S LiPo; 1-2 VBAT, 3-4 GND; no board fuse'
                r[5] = f'{DOWNSTREAM}'; r[6] = 'XIAO SGM6029C high-side switch limit, maximum (any downstream overload)'
        return rows
    edit_csv(SRC / 'parts.csv', parts); edit_csv(SRC / 'switch_ratings.csv', ratings)
    replace(SRC / 'power_check.py', [
        ('LIPO_CUTOUT = 1.95', f'LIPO_CUTOUT = {DOWNSTREAM}'),
        ('LiPo copper check, above the 1.8 A protected-cell cut-out (no board fuse)',
         'LiPo: XIAO SGM6029C switch limit, maximum (no board fuse)')])
    pn = SRC / 'placement_notes.md'; s = pn.read_text()
    i = s.index('"J_LIPO_UPS_BACKUP": {\n    "text": "BAT"')
    j = s.index('}', i)
    s = s[:i] + ('"J_LIPO_UPS_BACKUP": {\n    "text": "BAT",\n    "x": %.2f,\n    "y": %.2f,\n    "w_mm": 4,\n'
                 '    "h_mm": 1.5,\n    "rot": 0\n   ' % LABEL) + s[j:]
    pn.write_text(s)


def board():
    b = pcb.LoadBoard(str(REF / 'logic.kicad_pcb'))
    hits = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'BAT'
            and abs(mm(d.GetPosition().x) - 24.45) < 1 and abs(mm(d.GetPosition().y) - 109.6) < 1]
    assert len(hits) == 1, hits
    t = hits[0]; t.SetLayer(pcb.F_SilkS); t.SetMirrored(False); t.SetPosition(vec(*LABEL))
    pcb.SaveBoard(str(OUT / 'logic.kicad_pcb'), b)
    for name in ('logic.kicad_pro', 'logic.kicad_dru'):             # SaveBoard rewrites the project file
        shutil.copy2(REF / name, OUT / name)


def main():
    backup(); sources(); board()
    c = Contract(SRC)
    m = json.loads((OUT / 'manifest.json').read_text())
    m['inputs'] = c.input_hashes()
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('board', hashfile(OUT / 'logic.kicad_pcb')[:12])


if __name__ == '__main__':
    main()
