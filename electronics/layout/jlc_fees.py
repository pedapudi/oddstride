#!/usr/bin/env python3
"""Fewer JLC Extended part types on pdn2 and the logic board (2026-12-07). Values, part numbers and populate flags
only: no footprint, net or copper changes.

Owner: "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder most SMD
parts." JLC charges a loading fee for each Extended type per order, whatever the quantity, so two levers apply:
  merge   a type the board already uses, or a shared value, does the job (no labour added);
  hand    a through-hole part with few joints is fitted by the owner, so JLC never loads it (see HAND-FIT.md).

pdn2
  merge   The stop divider (stage-2 thermal cutoff, output overvoltage trip and battery UVLO all compare against it)
          becomes 6.9k over 28k (ratio 0.80229, was 29.4k over 120k, 0.80321: -0.11 %). The 28k is the R_BUCK_FB_T /
          R_OVP_OV_B type, so two 0.1 % types become one. Both stay 0.1 % 25 ppm/K thin film; verify.py stacks give
          cutoff 90.2-99.3 C (margins 2.1 K over full load, 0.9 K under the junction-limit reading; were 2.3 and 0.6)
          and OV trip 12.37-13.14 V inside 12.35-13.40 V.
  hand    C_BUCK_IN, C_RAW_1..3 (radial capacitors), J_UMBILICAL_PDN, J_PDN_EXT_XT30, J_LINK_PWR: 20 joints, 4 types.
logic
  merge   U_SUP_CANFD_PHY TJA1051T/3 -> TCAN1042HGVDRQ1, the type the four motor buses use. Same SOIC-8 pin-out
          (TXD, GND, VCC, RXD, VIO, CANL, CANH, pin 8); pin 8 is tied to ground, which is normal mode for both (TJA1051
          S = silent off, TCAN1042 STB = standby off). 5 Mbit/s FD, VIO 3.3 V, 70 mA dominant supply as budgeted.
  hand    J_UMBILICAL_LOGIC, J_FAN_1/2, J_ARGB, J_SBC_SYNC, J_ARGB_GND: 17 joints, 4 types.

Hand-fitted parts get populate 0 and the board's DNP and exclude-from-position attributes (as the core's user-fitted
fuses), so fab.py's JLC BOM and CPL leave them out; the LCSC codes stay so the owner can buy them in the same cart.

usage (from electronics/): tools/.venv/bin/python layout/jlc_fees.py pdn2|logic
Replaced sources go to <board>/superseded/before-jlc-fees/, replaced outputs to tools/out/<board>/superseded/before-jlc-fees/.
"""
import csv, json, shutil, sys
from pathlib import Path
E = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, dump, pcb
from gen import schematic

HAND = ('User fitted, through-hole, hand solder (2026-12-07): removes a JLC Extended loading fee; '
        'see HAND-FIT.md. Fallback: back to populate 1 (JLC fits it). ')
STOP = ('Stop divider (2026-12-07: 6.9k over 28k, ratio 0.80229, was 29.4k over 120k, 0.80321): the 28k is the '
        'R_BUCK_FB_T type, so the divider costs one 0.1 % Extended type instead of two. It sets the stage-2 thermal '
        'cutoff (90.2-99.3 C worst case, 2.1 K over full load, 0.9 K under the junction-limit reading), the output '
        'overvoltage trip (12.37-13.14 V in 12.35-13.40 V) and the battery UVLO (25.75 V on). 72 uA from the LM4040A. ')
CHANGES = {
    'pdn2': {
        'parts': {
            'R_STOP_REF': dict(value='6.9kohm 0.1% 25ppm/K', mpn='RT0603BRD076K9L', lcsc='C861541', notes=STOP +
                'Fallback: the previous pair RT0603BRD0729K4L (C861288) with RT0603BRD07120KL (C705720); or 2k (C6277173, '
                'the R_BUCK_FB_B type) over 8.2k RT0603BRD078K2L (C861589, +0.09 %; 0.25 mA from the reference): rerun verify.py'),
            'R_STOP_GND': dict(value='28kohm 0.1%', mpn='RT0603BRD0728KL', lcsc='C705756', notes=STOP +
                'Same type as R_BUCK_FB_T and R_OVP_OV_B. Fallback: AT0603BRD0728KL (C855763, same 0.1 % 25 ppm 0603)'),
            **{r: dict(populate='0', suffix=', user fitted', hand=True) for r in
               ('C_BUCK_IN', 'C_RAW_1', 'C_RAW_2', 'C_RAW_3', 'J_UMBILICAL_PDN', 'J_PDN_EXT_XT30', 'J_LINK_PWR')},
        },
        'pins': {},
    },
    'logic': {
        'parts': {
            'U_SUP_CANFD_PHY': dict(value='TCAN1042HGV CAN FD transceiver', mpn='TCAN1042HGVDRQ1', lcsc='C132550', notes=
                'Internal bus. TXD from supervisor D9, RXD to D8. VIO on +3V3_CLEAN; STB (pin 8) grounded: normal mode. '
                'TCAN1042HGV, the motor-bus type (2026-12-07, was TJA1051T/3: one Extended type fewer; same SOIC-8 pin-out, '
                'pin 8 grounded is normal mode on both): 5 Mbit/s FD, loop delay 175 ns max; bus speed is a firmware '
                'choice (D109). Fallback: TJA1051T/3/1J C38695 (Extended, 141k in stock; pin 8 S grounded is normal mode); '
                'TCAN1042HGVDR C124014 (Extended)'),
            **{r: dict(populate='0', suffix=', user fitted', hand=True) for r in
               ('J_UMBILICAL_LOGIC', 'J_FAN_1', 'J_FAN_2', 'J_ARGB', 'J_SBC_SYNC', 'J_ARGB_GND')},
        },
        'pins': {('U_SUP_CANFD_PHY', '8'): 'STB'},
    },
}


def backup(paths, keep):
    keep.mkdir(parents=True, exist_ok=True)
    for p in paths:
        if p.exists() and not (keep / p.name).exists(): shutil.copy2(p, keep / p.name)


def edit_csv(path, fn):
    rows = list(csv.DictReader(path.open(newline=''))); head = list(rows[0].keys())
    fn(rows)
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def main(board):
    ch = CHANGES[board]; src = E / board; out = E / 'tools/out' / board
    backup([src / n for n in ('parts.csv', 'netlist.csv', 'verify.py', 'CHANGES.md')], src / 'superseded/before-jlc-fees')
    backup([out / f'{board}.kicad_pcb', *out.glob('*.kicad_sch'), out / 'schematic.net', out / 'nc-map.json',
            out / 'schematic-check.json', out / 'manifest.json'], out / 'superseded/before-jlc-fees')
    values = {}
    def parts(rows):
        for r in rows:
            c = ch['parts'].get(r['ref'])
            if not c: continue
            if c.get('hand'):
                if r['populate'] == '0': values[r['ref']] = r['value']; continue   # already applied
                r['populate'] = '0'; r['value'] += c['suffix']
                r['notes'] = HAND + r['notes'].replace('Factory fitted, through-hole (D64). ', '').replace(' Factory fitted, through-hole (D64)', '')
            else:
                r.update({k: v for k, v in c.items() if k in ('value', 'mpn', 'lcsc', 'notes')})
            values[r['ref']] = r['value']
        assert set(values) == set(ch['parts']), set(ch['parts']) - set(values)
    def pins(rows):
        for r in rows:
            if (r['ref'], r['pad']) in ch['pins']: r['pin_name'] = ch['pins'][r['ref'], r['pad']]
    edit_csv(src / 'parts.csv', parts); edit_csv(src / 'netlist.csv', pins)
    c = Contract(src); schematic(c)                 # writes the sheets, schematic.net and its check into tools/out/<board>
    b = pcb.LoadBoard(str(out / f'{board}.kicad_pcb'))
    for ref, v in values.items():
        f = b.FindFootprintByReference(ref); f.SetValue(v)
        if c.byref[ref]['populate'] == '0':
            f.SetAttributes(f.GetAttributes() | pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_POS_FILES)
    for (ref, pad), name in ch['pins'].items():
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == pad: p.SetPinFunction(name)
    pcb.SaveBoard(str(out / f'{board}.kicad_pcb'), b)    # no zone refill: copper is unchanged
    m = json.loads(c.manifest.read_text()); c2 = Contract(src)
    m.update(inputs=c2.input_hashes(), parts=len(c2.parts), pins=len(c2.pins), nets=len(c2.nets)); dump(c2.manifest, m)
    print(board, 'changed', sorted(values), 'pins', sorted(ch['pins']))


if __name__ == '__main__':
    main(sys.argv[1])
