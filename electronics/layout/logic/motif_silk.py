"""Cell labels for the module-cell motif: the existing board labels move with their plugs.

  python motif_silk.py <board.kicad_pcb> [--notes logic/placement_notes.md]

Limb n (module centre cx, cy; offsets are the same in every row):
  'LIMB n'  (cx-19.0, cy)        between the A and B plugs, west of the module
  'A' / 'B' (cx-25.0, cy-/+1.1)  at the outer ends of the same strip, each beside its plug
  'CANn'    (cx+16.8, cy+5.85)   between the transceiver and the CAN GH3, on the GH3's side
Supervisor: 'SUPV' beside its socket's north-west corner and 'SUPV' at the outer end of its GH8.
"""
import sys, re, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb
from place_motif import CX, ROWS

def plan():
    m = {}
    for n, cy in ROWS.items():
        # all three in the 4 mm strip between the A and B plugs, west of the module: outside every courtyard, so
        # neither the plugged module nor a plug hides them (verify.py D40 label rule); the letters sit at the plug ends
        m[f'LIMB {n}'] = (f'U_XIAO_{n}', f'LIMB {n}', CX - 19.0, cy, 0)
        m[f'A{n}'] = (f'J_EXP_A_{n}', 'A', CX - 25.0, cy - 1.1, 0)
        m[f'B{n}'] = (f'J_EXP_B_{n}', 'B', CX - 25.0, cy + 1.1, 0)
        m[f'CAN{n}'] = (f'J_CAN_BUS_{n}', f'CAN{n}', CX + 16.8, cy + 5.85, 0)
    m['SUPV'] = ('U_XIAO_SUP_5', 'SUPV', 39.5, 43.6, 90)   # north of the module courtyard (y 46.45)
    m['SUP'] = ('J_EXP_SUP', 'SUPV', 55.15, 28.9, 0)
    m['RGB IO'] = ('J_SUP_RGB_GPIO', 'RGB IO', 44.9, 20.0, 90)
    return m

BACK = {'D7': (47.8, 35.4), 'P5': (47.8, 39.1)}   # wire-tap legends on the back, under each tap

def main(path, notes=None):
    b = pcb.LoadBoard(path)
    m = plan(); done = {}
    texts = [d for d in b.GetDrawings() if isinstance(d, pcb.PCB_TEXT)]
    used = set()
    # each label is the top-silk text that reads either its old name (first run) or its new text (later runs),
    # nearest to the part it names
    for key, (ref, text, x, y, rot) in m.items():
        fp = b.FindFootprintByReference(ref).GetPosition(); fx, fy = pcb.ToMM(fp.x), pcb.ToMM(fp.y)
        cands = [d for d in texts if b.GetLayerName(d.GetLayer()) == 'F.Silkscreen' and d.GetText() in (key, text) and id(d) not in used]
        if not cands: continue
        d = min(cands, key=lambda d: (d.GetText() != key, math.dist((pcb.ToMM(d.GetPosition().x), pcb.ToMM(d.GetPosition().y)), (fx, fy))))
        used.add(id(d))
        d.SetText(text); d.SetTextAngleDegrees(rot); d.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        bb = d.GetBoundingBox(); done[key] = (ref, text, x, y, rot, pcb.ToMM(bb.GetWidth()), pcb.ToMM(bb.GetHeight()))
    for d in texts:
        t = d.GetText()
        if b.GetLayerName(d.GetLayer()) == 'B.Silkscreen' and t in BACK:
            d.SetPosition(pcb.VECTOR2I(pcb.FromMM(BACK[t][0]), pcb.FromMM(BACK[t][1]))); done[t] = BACK[t]
    # each limb module's 'USB' end mark turns along the module edge, between the socket and the CAN transceiver
    # (at (cx+12.2, cy) it lay on the transceiver's outline)
    for n, cy in ROWS.items():
        f = b.FindFootprintByReference(f'U_XIAO_{n}')
        for g in f.GraphicalItems():
            if isinstance(g, pcb.PCB_TEXT) and g.GetText() == 'USB':
                g.SetTextAngleDegrees(90); g.SetPosition(pcb.VECTOR2I(pcb.FromMM(CX + 11.35), pcb.FromMM(cy)))
    missing = set(m) - set(done)
    if missing: raise SystemExit(f'labels not found: {sorted(missing)}')
    pcb.SaveBoard(path, b)
    if notes:
        p = Path(notes); s = p.read_text()
        blk = re.search(r'```json\s*\n(.*?)```', s, re.S)
        d = json.loads(blk[1]); lab = d['service']['labels']
        for t, v in done.items():
            if t in BACK: continue
            ref, text, x, y, rot, w, h = v
            e = lab[ref]; keep_w = e['w_mm'] if e['text'] == text else 0
            e.update(text=text, x=round(x, 3), y=round(y, 3), rot=rot)
            e['w_mm'] = round(max(keep_w, (h if rot % 180 else w) - .9, .8*1.5*len(text)) + .01, 2)   # bbox less the 0.45 mm margins
        # keep the block's own formatting: replace only the labels object
        txt = blk[1]
        i = txt.index('"labels"'); j = i + txt[i:].index('{'); depth = 0
        for k, ch in enumerate(txt[j:], j):
            depth += ch == '{'; depth -= ch == '}'
            if depth == 0: break
        txt = txt[:j] + json.dumps(lab) + txt[k+1:]
        json.loads(txt)
        p.write_text(s[:blk.start(1)] + txt + s[blk.end(1):])
    for t, v in done.items(): print(t, v)

if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[a.index('--notes') + 1] if '--notes' in a else None)
