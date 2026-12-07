"""Copper geometry and net facts for the review page, so a trace can be picked and its whole net highlighted.
Per board: track segments per copper layer (arcs as two chords), vias, pads, and per net the routed track length,
the straight-line minimum spanning tree over its pads (the shortest it could be) and its via count. Nets with a
copper pour are marked; their track length says little because the pour carries the current.
Coordinates are board-local mm with y up, origin at the outline's lower-left corner (the frame of boards.json).
Run with the project venv (pcbnew) on the review copies: nets.py logic pdn pdn2 breakout6 -> build/site/nets_<b>.json"""
import json, math, sys, collections
from pathlib import Path
import pcbnew

A = Path(__file__).resolve().parent / 'build'
mm = pcbnew.ToMM
r2 = lambda v: round(v, 2)

def mst(pts):
    if len(pts) < 2: return 0.0
    d = {i: math.dist(pts[0], pts[i]) for i in range(1, len(pts))}; s = 0.0
    while d:
        i = min(d, key=d.get); s += d.pop(i)
        for j in d: d[j] = min(d[j], math.dist(pts[i], pts[j]))
    return s

for b in sys.argv[1:]:
    brd = pcbnew.LoadBoard(str(A / 'boards' / f'{b}.kicad_pcb'))
    edges = [d for d in brd.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    bb = edges[0].GetBoundingBox()
    for d in edges[1:]: bb.Merge(d.GetBoundingBox())
    hw = edges[0].GetWidth() / 2
    gx0, gy1 = mm(bb.GetLeft() + hw), mm(bb.GetBottom() - hw)
    P = lambda p: (r2(mm(p.x) - gx0), r2(gy1 - mm(p.y)))
    cu = [brd.GetLayerName(l) for l in brd.GetEnabledLayers().CuStack()]
    names, idx = [], {}
    def ni(n):
        if n not in idx: idx[n] = len(names); names.append(n)
        return idx[n]
    segs = collections.defaultdict(list); vias = []; length = collections.Counter(); nvia = collections.Counter()
    for t in brd.GetTracks():
        n = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            vias.append([*P(t.GetPosition()), r2(mm(t.GetWidth(pcbnew.F_Cu))), ni(n)]); nvia[n] += 1; continue
        lay, w = brd.GetLayerName(t.GetLayer()), r2(mm(t.GetWidth()))
        chain = [t.GetStart(), t.GetMid(), t.GetEnd()] if t.Type() == pcbnew.PCB_ARC_T else [t.GetStart(), t.GetEnd()]
        for p, q in zip(chain, chain[1:]): segs[lay].append([*P(p), *P(q), w, ni(n)])
        length[n] += mm(t.GetLength())
    pads = []; padpts = collections.defaultdict(list); refs = collections.defaultdict(set)
    for f in brd.GetFootprints():
        for p in f.Pads():
            n = p.GetNetname()
            if not n: continue
            s = p.GetBoundingBox()
            lays = 'a' if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) else ('F' if p.IsOnLayer(pcbnew.F_Cu) else 'B')
            pads.append([*P(p.GetPosition()), r2(mm(s.GetWidth())), r2(mm(s.GetHeight())), ni(n), f.GetReference(), p.GetNumber(), lays])
            padpts[n].append(P(p.GetPosition())); refs[n].add(f.GetReference())
    pour = {z.GetNetname() for z in brd.Zones() if not z.GetIsRuleArea() and z.GetNetname()}
    nets = []
    for n in names:
        m = mst(padpts[n])
        nets.append(dict(n=n, len=r2(length[n]), mst=r2(m), vias=nvia[n], pads=len(padpts[n]), refs=sorted(refs[n])[:12],
                         nrefs=len(refs[n]), pour=n in pour))
    out = dict(layers=cu, segs={l: segs[l] for l in cu}, vias=vias, pads=pads, nets=nets)
    (A / 'site' / f'nets_{b}.json').write_text(json.dumps(out, separators=(',', ':')))
    print(b, 'layers', len(cu), 'segments', sum(len(v) for v in segs.values()), 'vias', len(vias), 'pads', len(pads), 'nets', len(nets))
