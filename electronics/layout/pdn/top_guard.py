#!/usr/bin/env python3
"""P64 upper-pack guard. Build a work board, inspect it, then use --adopt."""
import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ELECTRONICS = HERE.parents[1]
sys.path[:0] = [str(ELECTRONICS / 'tools'), str(ELECTRONICS / 'layout'), str(HERE)]
import boards_finish as flow
from common import Contract, dump, mm, pcb
from finish_pdn import Copper

TAG = 'top-guard'
SOURCE = ELECTRONICS / 'pdn'
OUT = ELECTRONICS / 'tools/out/pdn'
BACKUP = OUT / 'superseded' / f'before-{TAG}'
GROUND = 'PWR_GND'
SON = 'board:DRV0006A'
SOT = 'Package_TO_SOT_SMD:SOT-23'
flow.SRC["pdn"] = SOURCE


def prepare_contract():
    BACKUP.mkdir(parents=True, exist_ok=True)
    for path in (SOURCE / 'parts.csv', SOURCE / 'netlist.csv', OUT / 'pdn.kicad_pcb'):
        old = BACKUP / path.name
        if not old.exists():
            shutil.copy2(path, old)
    parts = {row['ref']: row for row in flow.rcsv(BACKUP / 'parts.csv')}
    pins = flow.rcsv(BACKUP / 'netlist.csv')

    def change(ref, template, notes, **fields):
        parts[ref].update({k: parts[template][k] for k in ('value', 'mpn', 'lcsc', 'class')})
        parts[ref].update(notes=notes, **fields)

    change('Q_TOPG', 'Q_TOPN', 'P64 160 V pull-down for Q_TOPS. The 60 V original sees up to 96.8 V with the master off.')
    change('R_TOP_IN', 'R_MSTR', 'P64 amplifier input current limit, 39k in series with the 27 V TVS.')
    parts['D_TOP'].update(value='BZT52C30 30V zener', mpn='BZT52C30', lcsc='C19077418', **{'class':'Preferred'},
                          notes='P64 supply clamp. The resistor-fed hot corner is 33.81 V before the follower drop.')
    parts['Q_TOPN']['notes'] = ('P64 LM358B supply follower, fed by a 30 V zener. The collector diode blocks '
                               'the discharge of C_TOP_V into a short. D_TOP_EB clamps reverse base-emitter voltage.')
    parts['Q_TOPS']['notes'] = ('P64 op-amp bias switch. D_TOPS_EB clamps reverse base-emitter voltage '
                               'during fast loss of VBAT_PROT.')
    parts['R_TOP_BIAS']['notes'] = ('P64 47k follower base feed. At the 21 V midpoint corner and a weak upper '
                                    'pack there is at least 170 uA available at the zener below its cold knee.')
    for row in pins:
        key = row['ref'], row['pad']
        if key == ('Q_TOPG', '1'):
            row.update(pin_name='B', net='TOP_GB')
        elif key == ('Q_TOPG', '2'):
            row.update(pin_name='E')
        elif key == ('Q_TOPG', '3'):
            row.update(pin_name='C')
        elif key == ('Q_TOPN', '3'):
            row.update(net='TOP_COL')
        elif key == ('Q_TOP', '1'):
            row.update(net='TOP_GATE')
    flow.wcsv(SOURCE / 'parts.csv', parts.values(), list(next(iter(parts.values()))))
    flow.wcsv(SOURCE / 'netlist.csv', pins, list(pins[0]))
    return parts


def build():
    fitted = prepare_contract()
    parts, pins, places = [], [], []

    def add(ref, template, position, pinout, notes, **fields):
        parts.append(dict(fitted[template], ref=ref, subsystem='SEQ', notes=notes, **fields))
        pins.extend((ref, str(i), name, net) for i, (name, net) in enumerate(pinout, 1))
        places.append((ref, *position))

    add('R_TOPG_B', 'R_TOPS_B', (92.65, 54.7, 0), [('1', 'SYS_PWR_EN'), ('2', 'TOP_GB')],
        'P64 100k base drive for the 160 V supply switch.')
    add('R_TOPG_PD', 'R_TOP_BIAS', (92.65, 52.7, 180), [('1', 'TOP_GB'), ('2', GROUND)],
        'P64 47k resistor diverts hot collector-base leakage away from the base-emitter junction.')
    add('D_TOP_EB', 'D_OFF_EDGE', (81.65, 57.9, 0), [('K', 'TOP_VB'), ('A', 'TOP_VCC')],
        'P64 clamps reverse VBE of the supply follower while C_TOP_V is charged.')
    add('D_TOP_ISO', 'D_OFF_EDGE', (82.2, 55.9, 0), [('K', 'TOP_COL'), ('A', 'VBAT_PROT')],
        'P64 blocks C_TOP_V discharge through the follower into a short on VBAT_PROT.')
    add('D_TOPS_EB', 'D_OFF_EDGE', (86.1, 54.6, 180), [('K', 'VBAT_PROT'), ('A', 'TOP_SWB')],
        'P64 clamps the PNP base above its emitter as VBAT_PROT collapses.')
    add('R_TOP_GATE', 'R_TOP_IN', (73.0, 52.35, 90), [('1', 'TOP_G'), ('2', 'TOP_GATE')],
        'P64 10k gate resistor bounds amplifier current through the gate clamp and the gate discharge rate.',
        value='10kohm 1%', mpn='0603WAF1002T5E', lcsc='C25804')
    add('D_TOP_GS', 'D_OFF_EDGE', (83.0, 51.55, 0),
        [('A1', 'TOP_GATE'), ('K2', ''), ('K1,A2', 'TOP_X')],
        'P64 positive VGS catch diode. The unused second junction has its cathode open. '
        '80 nA max at 150 C, including gate-clamp leakage in the trip window.',
        value='BAV199 low-leakage diode', mpn='BAV199,215', lcsc='C40919', footprint=SOT, **{'class':'Extended'})
    add('D_TOP_IN', 'D_OFF_EDGE', (73.65, 72.25, 180),
        [('GND', GROUND)] * 3 + [('IN', 'TOP_INP')] * 3 + [('GND', GROUND)],
        'P64 low-leakage input clamp. TI SLVSED6A 7.6 gives 0.45 uA max at 27 V and 85 C.',
        value='TVS2700DRVR 27V standoff', mpn='TVS2700DRVR', lcsc='C523797', footprint=SON, **{'class':'Extended'})

    board, path = flow.add_parts('pdn', parts, pins, places)
    for ref in ('Q_TOPG', 'R_TOP_IN', 'D_TOP'):
        board.FindFootprintByReference(ref).SetValue(fitted[ref]['value'])

    # Split only the final pieces of each existing trace. The rest of the
    # master-enable and op-amp feedback routes remain connected.
    def point(v):
        return round(mm(v.x), 3), round(mm(v.y), 3)

    def remove_track(net, a, b):
        found = [item for item in board.GetTracks()
                 if item.Type() != pcb.PCB_VIA_T and item.GetNetname() == net
                 and {point(item.GetStart()), point(item.GetEnd())} == {a, b}]
        assert len(found) == 1, (net, a, b)
        board.RemoveNative(found[0])

    remove_track('SYS_PWR_EN', (90.15, 61.25), (90.15, 60.75))
    remove_track('SYS_PWR_EN', (90.15, 60.75), (90.1, 60.7))
    remove_track('VBAT_PROT', (76.812, 57.25), (78.013, 57.25))
    remove_track('TOP_G', (75.1, 51.75), (74.1, 51.75))
    remove_track('SYS_PWR_EN', (90.1, 60.7), (89.2, 60.7))

    def change_via(net, xy, new_net=None):
        found = [item for item in board.GetTracks()
                 if item.Type() == pcb.PCB_VIA_T and item.GetNetname() == net and point(item.GetPosition()) == xy]
        assert len(found) == 1, (net, xy)
        if new_net:
            found[0].SetNet(board.FindNet(new_net))
        else:
            board.RemoveNative(found[0])

    change_via('SYS_PWR_EN', (90.1, 60.7))
    change_via('VBAT_PROT', (78.013, 57.25), 'TOP_COL')
    c = Contract(SOURCE)
    c.out = path.parent
    cu = Copper(c, board)
    at = cu.at

    def track(net, layer, *points):
        width = {GROUND: .25, 'VBAT_PROT': .30, 'SYS_PWR_EN': .20}.get(net, .18)
        cu.track(net, layer, points, width=width, check=False)

    def via(net, xy):
        cu.via(net, xy, check=False)

    # Keep the master-enable via off the new base pad. The two resistors
    # sit clear of the switch and their base connection runs on In4.
    for net, xy in [('SYS_PWR_EN', (89.95, 54.7)), ('SYS_PWR_EN', (90.2, 60.5)),
                    ('TOP_GB', (94.25, 54.7)), ('TOP_GB', (91.15, 61.45)),
                    (GROUND, (89.95, 52.7))]:
        via(net, xy)
    track('SYS_PWR_EN', 0, at('R_TOPG_B', 1), (89.95, 54.7))
    track('SYS_PWR_EN', 4, (89.95, 54.7), (89.95, 60.25), (90.2, 60.5))
    track('SYS_PWR_EN', 5, (90.2, 60.5), (89.2, 60.7))
    track('TOP_GB', 0, at('R_TOPG_B', 2), (94.25, 54.7))
    track('TOP_GB', 0, at('R_TOPG_PD', 1), at('R_TOPG_B', 2))
    track(GROUND, 0, at('R_TOPG_PD', 2), (89.95, 52.7))
    track('TOP_GB', 0, at('Q_TOPG', 1), (91.15, 61.45))
    track('TOP_GB', 4, (94.25, 54.7), (94.25, 55.45), (91.68, 58.02),
          (91.68, 58.92), (91.15, 59.45), (91.15, 61.45))

    # Reuse the earlier collector via as a signal. The isolating diode
    # and the clamp return sit alongside the follower.
    track('TOP_COL', 0, at('Q_TOPN', 3), (78.0125, 57.25))
    for net, xy in [('TOP_COL', (81.8, 55.9)), ('VBAT_PROT', (84.1, 54.75)),
                    ('TOP_VCC', (83.4, 57.9)), ('VBAT_PROT', (87.85, 54.6))]:
        via(net, xy)
    track('TOP_COL', 0, at('D_TOP_ISO', 1), (81.8, 55.9))
    track('TOP_COL', 5, (81.8, 55.9), (78.7, 55.9), (78.0125, 56.5875), (78.0125, 57.25))
    track('VBAT_PROT', 0, at('D_TOP_ISO', 2), (83.38, 55.47), (84.1, 54.75))
    track('VBAT_PROT', 0, at('D_TOPS_EB', 1), (87.85, 54.6))
    track('VBAT_PROT', 4, (84.1, 54.75), (85.05, 54.6), (87.85, 54.6))
    track('VBAT_PROT', 5, (87.85, 54.6), (87.85, 56.8625), (86.2625, 58.45))
    track('TOP_SWB', 0, at('D_TOPS_EB', 2), at('Q_TOPS', 1))
    track('TOP_VB', 0, at('D_TOP_EB', 1), (79.45, 57.9))
    track('TOP_VCC', 0, at('D_TOP_EB', 2), (83.4, 57.9))
    track('TOP_VCC', 4, (83.4, 57.9), (82.55, 57.05), (78.85, 57.05))

    # TOP_G remains the op-amp output and feeds the presence divider.
    track('TOP_G', 0, at('R_TOP_GATE', 1), (73.65, 53.175), (74.1, 52.725), (74.1, 51.75))
    track('TOP_GATE', 0, at('R_TOP_GATE', 2), (73.0, 50.9), (73.35, 50.55), (74.85, 50.55), (75.05, 50.78), at('Q_TOP', 1))
    for net, xy in [('TOP_GATE', (75.05, 50.78)), ('TOP_GATE', (82.1, 49.85)),
                    ('TOP_X', (84.75, 51.55)), ('TOP_X', (74.6, 53.55))]:
        via(net, xy)
    track('TOP_GATE', 0, at('D_TOP_GS', 1), (82.1, 49.85))
    track('TOP_GATE', 5, (75.05, 50.78), (81.17, 50.78), (82.1, 49.85))
    track('TOP_X', 0, at('D_TOP_GS', 3), (84.75, 51.55))
    track('TOP_X', 4, (74.6, 53.55), (76.6, 51.55), (84.75, 51.55))
    track('TOP_X', 0, (74.6, 53.55), (75.1, 53.65))

    # Keep the input clamp on the pin side of the 39k series resistor.
    # Its thermal pad has a short trace to the ground via and all three grounds.
    track('TOP_INP', 0, at('D_TOP_IN', 4), at('D_TOP_IN', 5), at('D_TOP_IN', 6))
    via('TOP_INP', (73.21, 73.55))
    track('TOP_INP', 0, at('D_TOP_IN', 6), (72.675, 73.24), (72.985, 73.55), (73.21, 73.55))
    track('TOP_INP', 4, (71.0, 69.15), (71.90, 70.05), (71.90, 72.24), (73.21, 73.55))
    track(GROUND, 0, at('D_TOP_IN', 1), at('D_TOP_IN', 2), at('D_TOP_IN', 3))
    track(GROUND, 0, at('D_TOP_IN', 7), at('D_TOP_IN', 2), (74.625, 73.15), (75.125, 73.65), (75.55, 73.65))
    via(GROUND, (75.55, 73.65))
    return flow.save(board, path)


def adopt():
    flow.adopt('pdn', TAG)
    c = Contract(SOURCE)
    manifest = json.loads(c.manifest.read_text())
    manifest.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, manifest)
    shutil.copy2(OUT / 'finish-work/drc.json', OUT / 'checks-drc.json')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adopt', action='store_true')
    args = parser.parse_args()
    adopt() if args.adopt else build()
