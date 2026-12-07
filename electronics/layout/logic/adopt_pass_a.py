"""Adopt the checked Pass A/B board (run from electronics/ after pass_a.sh and its checks).

  python adopt_pass_a.py

Refuses unless tools/out/logic/passA-work/drc-final.json reads 0 errors, 0 unconnected, 0 parity. Copies the board
and the schematic that xt30_board.py regenerated (renamed 12 V plugs) into tools/out/logic/, keeping the replaced files
in tools/out/logic/superseded/before-passA/; rewrites every row of logic/positions.csv and tools/out/logic/positions.csv
from the board (old plug names follow REN); writes each service label's place and size from the board text into
logic/placement_notes.md (w_mm = text box less its 0.45 mm margins, rounded up); refreshes the manifest.
"""
import csv, json, math, re, shutil, sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(E/'tools')]
from common import Contract, pcb, dump

REN = {'J_UMBILICAL_LOGIC_XT60': 'J_UMBILICAL_LOGIC', 'J_ORIN_12V_XT60': 'J_ORIN_12V'}
OUT = E/'tools/out/logic'; WORK = OUT/'passA-work'; KEEP = OUT/'superseded'/'before-passA'

def main():
    rep = json.loads((WORK/'drc-final.json').read_text())
    err = sum(v['severity'] == 'error' for v in rep['violations'])
    if (err, len(rep['unconnected_items']), len(rep['schematic_parity'])) != (0, 0, 0): raise SystemExit('not adopted: DRC not clean')
    KEEP.mkdir(parents=True, exist_ok=True)
    files = [OUT/'logic.kicad_pcb', *OUT.glob('*.kicad_sch'), OUT/'schematic.net', OUT/'nc-map.json', OUT/'schematic-check.json', OUT/'positions.csv', OUT/'manifest.json']
    for p in files:
        if p.exists() and not (KEEP/p.name).exists(): shutil.copy2(p, KEEP/p.name)
    for p in [E/'logic/positions.csv', E/'logic/placement_notes.md']:
        k = E/'logic/superseded/before-passA'; k.mkdir(parents=True, exist_ok=True)
        if not (k/p.name).exists(): shutil.copy2(p, k/p.name)
    for src in [WORK/'logic.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK/'schematic.net', WORK/'nc-map.json', WORK/'schematic-check.json']:
        shutil.copy2(src, OUT/src.name)
    b = pcb.LoadBoard(str(OUT/'logic.kicad_pcb')); mm = pcb.ToMM
    for p in [E/'logic/positions.csv', OUT/'positions.csv']:
        rows = list(csv.DictReader(p.open(newline='')))
        for r in rows:
            r['ref'] = REN.get(r['ref'], r['ref']); f = b.FindFootprintByReference(r['ref'])
            if f is None: raise SystemExit(f'{r["ref"]} not on the board')
            q = f.GetPosition(); a = round(f.GetOrientationDegrees(), 3) % 360
            r.update(x=round(mm(q.x), 3), y=round(mm(q.y), 3), rotation=int(a) if a == int(a) else a)
        with p.open('w', newline='') as fh:
            w = csv.DictWriter(fh, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    # labels: the top-silk text of each entry, nearest its old place
    notes = E/'logic/placement_notes.md'; s = notes.read_text()
    blk = re.search(r'```json\s*\n(.*?)```', s, re.S); txt = blk[1]; d = json.loads(txt); lab = d['service']['labels']
    texts = [t for t in b.GetDrawings() if isinstance(t, pcb.PCB_TEXT) and t.GetLayer() == pcb.F_SilkS]
    for ref, e in lab.items():
        c = [t for t in texts if t.GetText() == e['text']]
        if not c: print('label not on board', ref, e['text']); continue
        fp = b.FindFootprintByReference(ref).GetPosition()
        t = min(c, key=lambda t: math.dist((mm(t.GetPosition().x), mm(t.GetPosition().y)), (mm(fp.x), mm(fp.y))))
        bb = t.GetBoundingBox(); rot = int(round(t.GetTextAngleDegrees())) % 180
        e.update(x=round(mm(t.GetPosition().x), 3), y=round(mm(t.GetPosition().y), 3), rot=rot,
                 w_mm=round((mm(bb.GetHeight()) if rot else mm(bb.GetWidth())) - .9 + .01, 2))
        e['w_mm'] = max(e['w_mm'], round(.8*1.5*len(e['text']) + .01, 2))
    i = txt.index('"labels"'); j = i + txt[i:].index('{'); depth = 0
    for k, ch in enumerate(txt[j:], j):
        depth += ch == '{'; depth -= ch == '}'
        if depth == 0: break
    txt = txt[:j] + json.dumps(lab) + txt[k+1:]; json.loads(txt)
    notes.write_text(s[:blk.start(1)] + txt + s[blk.end(1):])
    c = Contract(E/'logic'); m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets)); dump(c.manifest, m)
    print('adopted')

if __name__ == '__main__':
    main()
