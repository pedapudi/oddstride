#!/usr/bin/env python3
"""JLC placement of parts whose pad count differs from JLC's footprint, by copper coverage and pin function.

check_cpl.py tests each JLC pad against the nearest pad centre of the part. Where our footprint merges
several leads into one copper pad (the TOLL source comb, an ASR shunt's Kelvin pads) that test cannot
pass even when the placement is right. This script places JLC's own EasyEDA footprint at the CPL point
and rotation that fab.placements() writes (the same transform as check_cpl.py), and for every JLC pad
reports which of our copper pads contains its centre (KiCad's pad hit test on the real pad shape) and
whether that pad's pin function matches JLC's symbol label for the pad (G on G, S on S, D on D, ...;
a JLC pin labelled only by its number is judged by copper alone).
JLC data: JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com).

usage (from electronics/): tools/.venv/bin/python -I reviews/readiness/check_cpl_cover.py <vendor dir> <cache.json> board [KEY=dx,dy[,offset] ...] ref...
  KEY=dx,dy[,offset] tries an origin shift (and rotation offset) for one rotation_offsets.csv key (MPN) without editing the file, to test a
  proposed fix; the reported body offset is JLC's package outline (layer 48) centre against our F.Fab centre.
"""
import csv, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; E = HERE.parents[1]
sys.path[:0] = [sys.argv[1], str(E / 'tools')]
from jlcfootprint import easyeda_parse as ep  # noqa: E402
from jlcfootprint.geometry import easyeda_pads_to_mm  # noqa: E402
import fab  # noqa: E402
from common import Contract, pcb  # noqa: E402

cache = json.loads(Path(sys.argv[2]).read_text())
SRC = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
board = sys.argv[3]
trial = dict(a.split('=', 1) for a in sys.argv[4:] if '=' in a); refs = [a for a in sys.argv[4:] if '=' not in a]
if trial:
    _rows = fab.rows
    def rows(path):
        out = list(_rows(path))
        for r in out:
            if r.get('key') in trial:
                v = trial[r['key']].split(',')
                r['dx_mm'], r['dy_mm'] = v[:2]
                if len(v) > 2: r['offset_deg'] = v[2]
        return out
    fab.rows = rows
c = Contract(SRC[board]); parts = {p['ref']: p for p in c.parts}
b = pcb.LoadBoard(str(c.pcb))
cpl = {r[0]: r for r in fab.placements(c, b)[0]}
names = {(r['ref'], r['pad']): r['pin_name'] for r in csv.DictReader(open(SRC[board]/'netlist.csv'))}
norm = lambda s: re.sub(r'[^A-Z]', '', (s or '').upper())[:1]   # first letter: G, S, D, K, A, I ...
for ref in refs:
    lcsc = parts[ref]['lcsc']; h = cache[lcsc]['hit']
    rec = ep.assemble_record(lcsc, ep.DeviceHit(**h), ep.parse_puuid_response(cache[lcsc]['fp'], h['puuid']),
                             ep.parse_symbol_response(cache[lcsc]['sym'], h['symbol_uuid']) if cache[lcsc].get('sym') else None)
    label = {q.number: q.label for q in rec.symbol_pins}
    fp = b.FindFootprintByReference(ref)
    _, X, Y, _, rot = cpl[ref]; X, Y, rot = float(X[:-2]), float(Y[:-2]), float(rot); a = math.radians(rot)
    out, ok = [], True
    for p in easyeda_pads_to_mm(rec.pads):
        u, v = p.x, -p.y
        gx, gy = X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a)
        pt = pcb.VECTOR2I(pcb.FromMM(gx), pcb.FromMM(-gy))
        hit = [q.GetNumber() for q in fp.Pads() if q.GetNumber() and q.HitTest(pt)]
        ours = names.get((ref, hit[0]), '') if hit else ''
        lab = label.get(p.number, '')
        same = bool(hit) and (not norm(lab) or norm(ours) == norm(lab))   # a numbered-only JLC pin names no function
        ok &= same
        out.append(f"JLC {p.number}({label.get(p.number, '?')})->{'/'.join(hit) or 'none'}({ours})" + ('' if same else ' MISMATCH'))
    # Package body: JLC's component-shape outline (EasyEDA layer 48) against the centre of our F.Fab outline.
    body = [json.loads(l) for l in cache[lcsc]['fp']['result']['dataStr'].splitlines() if l.startswith('["POLY"')]
    body = [s[6] for s in body if s[4] == 48 and isinstance(s[6], list) and s[6] and not isinstance(s[6][0], str)]
    dev = ''
    if body:
        pts = [v for s in body for v in s if not isinstance(v, str)]
        bx = [pts[i] * 0.0254 for i in range(0, len(pts), 2)]; by = [-pts[i] * 0.0254 for i in range(1, len(pts), 2)]   # mil, Y up
        u, v = (min(bx) + max(bx)) / 2, -(min(by) + max(by)) / 2                                                    # mm, Y up as check_cpl
        gx, gy = X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a)
        fab_bb = [g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayerName() == 'F.Fab']
        fx = pcb.ToMM((min(q.GetLeft() for q in fab_bb) + max(q.GetRight() for q in fab_bb)) / 2)
        fy = pcb.ToMM((min(q.GetTop() for q in fab_bb) + max(q.GetBottom() for q in fab_bb)) / 2)
        dev = f'; JLC body centre {math.hypot(gx - fx, -gy - fy):.2f} mm from our F.Fab centre'
    print(f"{board} {ref} {lcsc} rot {rot:g}: {'every JLC pad centre on our copper of the same function' if ok else 'CHECK'}{dev}; " + ', '.join(out))
