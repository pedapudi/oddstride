#!/usr/bin/env python3
"""Orin port capped at 45 W by the TPS259814L current limit (owner, 2026-12-05: "orin nano / orin nx. cap at 45W").

Current limit (TI TPS25981 SLVSGG6D, Eq. 7 and section 6.5): ILIM = 6585 / RILM. The sheet's nearest rows below 5 A
give 2.64 / 2.98 / 3.32 A at 2212 ohm (-11.4 / +11.4 %); the 1102 ohm row is -9.2 / +9.0 %. The wider 2212 ohm
row is used for both corners. RILM = 1k + 470R (both 1 %) = 1470 ohm:
  nominal 6585/1470 = 4.480 A; lowest 4.480 x 0.886 / 1.01 = 3.929 A; highest 4.480 x 1.114 / 0.99 = 5.042 A.
Low line (logic/verify.py model): 11.76 V supply minimum, less 15 mohm common feed at (5.61 A logic + 3.93 A) and
15 mohm + 1.5 x 5.6 mohm blade on the Orin path at 3.93 A = 11.525 V. 3.929 A x 11.525 V = 45.3 W >= 45 W.
Highest delivered: 5.042 A x 12.24 V (supply maximum) = 61.7 W; the +-11 % limit tolerance sets this, not a choice.
RILM 1470 ohm also meets the sheet's UL 2367 listing condition (RILM >= 1.47 kohm).
F_ORIN stays the 10 A 58 V ATO blade (D69): 10 A x 0.75 life x 0.80 at 65 C = 6.0 A >= 5.04 A eFuse maximum.

Edits: R_ORIN_ILM_B 33R (C23140) -> 470R 1 % (0603WAF4700T5E, C23179, Basic; already on this board);
parts.csv, switch_ratings.csv; power_check.py JET 7.02 -> 5.04; buck_thermal.py / airflow.py Orin heat at the
45 W load (3.91 A at 11.525 V); board value text; schematic regenerated. Rerunnable from ref/pre-orin-45w/.

usage (from electronics/): tools/.venv/bin/python layout/logic/orin_45w.py
"""
import csv, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, hashfile
from gen import schematic

SRC = E / 'logic'
OUT = E / 'tools/out/logic'
REF = HERE / 'ref/pre-orin-45w'
WORK = OUT / 'orin-45w-work'
SOURCES = {'parts.csv': SRC, 'switch_ratings.csv': SRC, 'power_check.py': SRC, 'buck_thermal.py': HERE, 'airflow.py': HERE}
JHI, JLO, LOAD = 5.04, 3.93, 3.91          # A: eFuse highest, lowest; 45 W at 11.525 V


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'logic.kicad_pcb').exists():
        for name, d in SOURCES.items():
            shutil.copy2(d / name, REF / name)
        for name in ('logic.kicad_pcb', 'logic.kicad_pro', 'logic.kicad_dru'):
            shutil.copy2(OUT / name, REF / name)
    for name, d in SOURCES.items():
        shutil.copy2(REF / name, d / name)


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
            if r[0] == 'R_ORIN_ILM_B':
                r[1:4] = ['470R 1%', '0603WAF4700T5E', 'C23179']; r[7] = 'Basic'
                r[8] = 'With R_ORIN_ILM: 1470 ohm, 45 W cap'
            if r[0] == 'R_ORIN_ILM':
                r[8] = 'In series with R_ORIN_ILM_B: 1470 ohm'
            if r[0] == 'U_EFUSE_ORIN':
                r[8] = 'Orin switch. Latch-off. 3.93 to 5.04 A with ITIMER open (45 W cap at 11.53 V low line).'
            if r[0] == 'F_ORIN':
                r[8] = ('10 A, 58 V DC automotive blade, standard ATO/ATC body, any brand. Never a 32 V blade. Same blade '
                        'family and clips as board 1 (D69). Carries the 5.04 A eFuse maximum with the 25 % life margin at 65 C')
        return rows
    def ratings(rows):
        for r in rows:
            if r[0] == 'U_EFUSE_ORIN':
                r[4], r[5] = f'{LOAD}', f'{JHI}'; r[11] = f'{10/LOAD:.2f}'; r[13] = f'{LOAD**2*.0084:.2f} W at 8.4 mohm'
            if r[0] == 'F_ORIN':
                r[4], r[5] = f'{JHI}', f'{JHI*2.42:.1f}'
                r[10] = '10 A x 0.75 life x 0.80 at 65 C (Littelfuse ATO2BP 10 A: 8 A at 65 C)'
                r[11] = f'{6.0/JHI:.3f}'; r[12] = '1.0'
                r[14] = 'Owner 45 W cap, 2026-12-05: eFuse maximum 5.04 A (1470 ohm). D75 derating gap closed.'; r[15] = 'pass'
        return rows
    edit_csv(SRC / 'parts.csv', parts); edit_csv(SRC / 'switch_ratings.csv', ratings)
    replace(SRC / 'power_check.py', [('JET = 7.02;', 'JET = 5.04;'),
                                     ('# Orin eFuse, 5 V eFuses', '# Orin eFuse maximum at 1470 ohm (45 W cap), 5 V eFuses')])
    replace(HERE / 'buck_thermal.py', [("watts('U_EFUSE_ORIN',5.75**2*.0084)", "watts('U_EFUSE_ORIN',3.91**2*.0084)   # 45 W at 11.53 V"),
                                       ("watts(ref,5.75**2*.0095/2)", "watts(ref,3.91**2*.0095/2)")])
    replace(HERE / 'airflow.py', [("(r'U_EFUSE_ORIN$', 5.75**2*.0084, 40, 125, 'TPS259814L at 5.75 A;",
                                   "(r'U_EFUSE_ORIN$', 3.91**2*.0084, 40, 125, 'TPS259814L at 3.91 A (45 W);")])


def regenerate_schematic():
    c = Contract(SRC)
    WORK.mkdir(exist_ok=True)
    c.out = WORK
    schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    return c


def board():
    b = pcb.LoadBoard(str(REF / 'logic.kicad_pcb'))
    f = b.FindFootprintByReference('R_ORIN_ILM_B')
    f.SetValue('470R 1%')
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
