#!/usr/bin/env python3
"""Readiness should-fix edits on the routed pdn2, logic and breakout6 boards (2026-12-08).

Each edit is the smallest change that clears one item of reviews/readiness/REPORT.md. It runs on a work copy
(tools/out/<board>/finish-work/), refills the zones and runs KiCad DRC with schematic parity. --adopt copies the
work board over the committed one when DRC is 0 errors, 0 unconnected, 0 parity, keeps the previous board in
tools/out/<board>/superseded/before-<edit>/, copies any changed footprint into tools/out/<board>/lib.pretty, and
refreshes the manifest input hashes.

usage (from electronics/): tools/.venv/bin/python layout/boards_finish.py <edit> [--adopt]
edits: see EDITS at the end of the file.
"""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parent
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, dump

mm, nm = pcb.ToMM, pcb.FromMM
SRC = {'pdn2': E / 'pdn2', 'logic': E / 'logic', 'breakout6': E / 'pdn' / 'breakout6'}


def v(x, y): return pcb.VECTOR2I(nm(x), nm(y))


def work(board):
    out = E / 'tools/out' / board; w = out / 'finish-work'; w.mkdir(exist_ok=True)
    for f in [f'{board}.kicad_pcb', f'{board}.kicad_pro', f'{board}.kicad_dru', 'fp-lib-table', *[p.name for p in out.glob('*.kicad_sch')]]:
        if (out / f).exists(): shutil.copy2(out / f, w / f)
    shutil.copytree(out / 'lib.pretty', w / 'lib.pretty', dirs_exist_ok=True)
    for f in (SRC[board] / 'lib.pretty').glob('*.kicad_mod'): shutil.copy2(f, w / 'lib.pretty' / f.name)
    return w / f'{board}.kicad_pcb'


def drc(path):
    rep = path.parent / 'drc.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--all-track-errors',
                    '--severity-all', '-o', str(rep), str(path)], check=True, capture_output=True)
    d = json.loads(rep.read_text())
    return (sum(x['severity'] == 'error' for x in d['violations']), len(d['unconnected_items']),
            len(d['schematic_parity']), sum(x['severity'] == 'warning' for x in d['violations'])), d


def save(b, path, refill=True):
    if refill: pcb.ZONE_FILLER(b).Fill(b.Zones())
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    s, d = drc(path)
    print(f'{path.parent.parent.name} work board: errors %d, unconnected %d, parity %d, warnings %d' % s)
    for x in d['violations']:
        if x['severity'] == 'error': print('  ', x['type'], x['description'], [i['description'] for i in x['items']][:2])
    return s


def adopt(board, tag):
    out = E / 'tools/out' / board; w = out / 'finish-work'
    s, _ = drc(w / f'{board}.kicad_pcb')
    if s[:3] != (0, 0, 0): raise SystemExit(f'{board} not adopted: DRC {s}')
    keep = out / 'superseded' / f'before-{tag}'; keep.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out / f'{board}.kicad_pcb', keep / f'{board}.kicad_pcb')
    shutil.copy2(w / f'{board}.kicad_pcb', out / f'{board}.kicad_pcb')
    for f in (SRC[board] / 'lib.pretty').glob('*.kicad_mod'):
        o = out / 'lib.pretty' / f.name
        if not o.exists() or o.read_bytes() != f.read_bytes():
            if o.exists(): shutil.copy2(o, keep / f.name)
            shutil.copy2(f, o)
    c = Contract(SRC[board]); m = json.loads(c.manifest.read_text()); m.update(inputs=c.input_hashes()); dump(c.manifest, m)
    print(f'{board}: adopted ({tag}); DRC errors %d, unconnected %d, parity %d, warnings %d' % s)


# ---------------------------------------------------------------- item 2: XT30(2+2) signal holes
# Amass XT30PW(2+2)-M (LCSC C19268030) p.3, installation: signal pins 0.60 x 0.60 mm square, diagonal 0.85 mm. The maker
# gives no hole for them. A 0.9 mm drill finishes at 0.82 mm at JLC's -0.08 mm plated-hole tolerance, under the
# diagonal; 1.0 mm finishes at 0.92 mm or more. The pad grows from 1.42 to 1.52 mm so the copper ring stays 0.26 mm,
# over the 0.254 mm the board checks ask for 2 oz and plated part holes (tools/check.py, pdn2 verify LAY-3).
XT30_FP = 'XT30PW-2P2-M'; XT30_DRILL, XT30_PAD = 1.0, 1.52


def xt30_footprint():
    for d in (E / 'pdn2/lib.pretty', E / 'pdn/breakout6/lib.pretty'):
        f = d / f'{XT30_FP}.kicad_mod'; t = f.read_text()
        if '(size 1.42 1.42) (drill 0.9)' in t:
            t = t.replace('(size 1.42 1.42) (drill 0.9)', f'(size {XT30_PAD} {XT30_PAD}) (drill {XT30_DRILL})')
            t = t.replace('signal holes 0.6 square', 'signal pins 0.6 square (holes 1.0, pads 1.52: the pin diagonal is 0.85)')
            f.write_text(t)
        assert t.count(f'(size {XT30_PAD} {XT30_PAD}) (drill {XT30_DRILL})') == 2, f


def xt30_holes(board):
    xt30_footprint()
    path = work(board); b = pcb.LoadBoard(str(path)); n = 0
    for fp in b.GetFootprints():
        if str(fp.GetFPID().GetLibItemName()) != XT30_FP: continue
        for p in fp.Pads():
            if p.GetNumber() in ('3', '4'):
                assert abs(mm(p.GetDrillSize().x) - .9) < 1e-6 and abs(mm(p.GetSize().x) - 1.42) < 1e-6, (fp.GetReference(), p.GetNumber())
                p.SetDrillSize(pcb.VECTOR2I(nm(XT30_DRILL), nm(XT30_DRILL))); p.SetSize(pcb.VECTOR2I(nm(XT30_PAD), nm(XT30_PAD))); n += 1
    print(f'{board}: {n} signal pads set to {XT30_DRILL} mm drill, {XT30_PAD} mm pad')
    return save(b, path)


EDITS = {
    'xt30-holes': (['pdn2', 'breakout6'], xt30_holes),
}

if __name__ == '__main__':
    name = sys.argv[1]; boards, fn = EDITS[name]
    for bd in boards:
        adopt(bd, name) if '--adopt' in sys.argv else fn(bd)
