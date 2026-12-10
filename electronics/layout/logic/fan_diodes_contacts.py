#!/usr/bin/env python3
"""Add local fan OUT clamps and fit 85 °C spring contacts on the routed logic board.

Run from electronics/ with tools/.venv/bin/python, then run again with --adopt
after reviewing the work board. The previous board is kept under superseded/.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import boards_finish as bf
from boards_finish import nm, pcb, rcsv, track, v, wcsv

BOARD = 'logic'
TAG = 'fan-diodes'
SRC = bf.SRC[BOARD]
BACKUP = bf.E / 'tools/out' / BOARD / 'superseded' / f'before-{TAG}' / f'{BOARD}.kicad_pcb'
GROUND = 'LOGIC_GND'
CONTACT_NOTE = (
    'Xinyangze A.0 drawing p. 3: -40 to +85 °C. Mounted model at 3 m/s and 35 °C inlet: '
    '74.5 °C (69–80 °C). JLC listed 94 on 2026-12-10, with 64 fitted per two-board order. '
    'Fallback: YZ02615125R-01 C54799669 (Extended), physically equivalent '
    "(same materials per both drawings); its 70 °C rating is the maker's figure."
)
DIODE_NOTE = (
    'Local OUT clamp for inductive fan turn-off (TI SLVSFC9C pp. 60–63). '
    '40 V reverse rating and 9 A single 8.3 ms surge rating (JSCJ Rev D p. 1). '
    'The 10 µF output capacitor handles cable energy, and the diode catches local negative spikes.'
)
DIODES = [
    dict(ref=f'D_FAN{k}_OUT', value='B5819W', mpn='B5819W SL', lcsc='C8598',
         footprint='Diode_SMD:D_SOD-123', subsystem='FANS', populate='1',
         notes=DIODE_NOTE, **{'class': 'Basic'})
    for k in (1, 2)
]
PINS = [
    pin
    for k in (1, 2)
    for pin in ((f'D_FAN{k}_OUT', '1', 'K', f'FAN{k}_12V'),
                (f'D_FAN{k}_OUT', '2', 'A', GROUND))
]
DIODES_AT = [('D_FAN1_OUT', 31.55, 9.15, 0), ('D_FAN2_OUT', 46.0, 9.3, 0)]
CAPS_AT = [('C_FAN2_OUT', 41.45, 8.55, 180), ('C_FAN2_DVDT', 40.65, 11.15, 90)]
LABELS_AT = {'FAN 1': (23.0, 10.6, 0), 'FAN 2': (37.7, 3.85, 90)}


def swap_contacts():
    path = SRC / 'parts.csv'
    rows = rcsv(path)
    contacts = [row for row in rows if row['ref'].startswith('POGO_XIAO')]
    assert len(contacts) == 32
    for row in contacts:
        assert row['footprint'] == 'board:PogoPin_SMD_D2.0mm_H12.5mm'
        assert row['lcsc'] in ('C54799669', 'C7429476')
        row.update(mpn='YZ113915125R-01', lcsc='C7429476', notes=CONTACT_NOTE)
    wcsv(path, rows, list(rows[0]))


def move_caps(board, path):
    positions = {ref: (x, y, angle) for ref, x, y, angle in CAPS_AT}
    for ref, (x, y, angle) in positions.items():
        footprint = board.FindFootprintByReference(ref)
        footprint.SetPosition(v(x, y))
        footprint.SetOrientationDegrees(angle)
    for table in (SRC / 'positions.csv', path.parent / 'positions.csv'):
        rows = rcsv(table)
        for row in rows:
            if row['ref'] in positions:
                x, y, angle = positions[row['ref']]
                row.update(x=x, y=y, rotation=angle)
        wcsv(table, rows, list(rows[0]))


def ground_drop(board, pad, hole):
    via = pcb.PCB_VIA(board)
    via.SetPosition(v(*hole))
    via.SetWidth(nm(0.6))
    via.SetDrill(nm(0.3))
    via.SetNet(board.FindNet(GROUND))
    board.Add(via)
    track(board, GROUND, [pad, hole], 0.4)


def edit():
    swap_contacts()
    board, path = bf.add_parts(BOARD, DIODES, PINS, DIODES_AT, SRC / 'positions.csv')
    # Preserve the single net name on each eFuse pin drawn in two pieces.
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            split = re.fullmatch(r'(unconnected-\(.*\))_\d+', pad.GetNetname())
            if split and board.FindNet(split[1]) is not None:
                pad.SetNet(board.FindNet(split[1]))

    move_caps(board, path)
    for item in list(board.GetTracks()):
        if item.GetNetname() in ('FAN2_12V', 'FAN2_DVDT'):
            # The original fan 2 OUT and dV/dT tracks only reached the old capacitors.
            assert item.GetClass() == 'PCB_TRACK' and item.GetLayer() == pcb.F_Cu
            board.Remove(item)
    for item in board.GetDrawings():
        if item.GetClass() == 'PCB_TEXT' and item.GetText() in LABELS_AT:
            x, y, angle = LABELS_AT[item.GetText()]
            item.SetPosition(v(x, y))
            item.SetTextAngleDegrees(angle)

    # Pads take short side branches off the existing F.Cu OUT pours.
    # Dedicated ground vias close the switching loops over the inner ground plane.
    track(board, 'FAN2_12V', [(42.4, 8.55), (43.0, 8.55)], 0.8)
    track(board, 'FAN2_DVDT', [(42.68, 11.6), (42.63, 11.55), (41.025, 11.55), (40.65, 11.925)], 0.2)
    ground_drop(board, (33.2, 9.15), (33.2, 8.19))
    ground_drop(board, (47.65, 9.3), (47.65, 10.265))
    ground_drop(board, (40.5, 8.55), (40.5, 7.46))
    ground_drop(board, (40.65, 10.375), (39.65, 10.65))

    if not pcb.SaveBoard(str(path), board):
        raise OSError(f'Could not save {path}')
    bf.refill(path)


if __name__ == '__main__':
    if BACKUP.exists():
        raise SystemExit(f'The edit was already adopted. The original board is at {BACKUP}.')
    if '--adopt' in sys.argv:
        bf.adopt(BOARD, TAG)
    else:
        edit()
