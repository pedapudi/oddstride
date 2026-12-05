#!/usr/bin/env python3
"""Classify open signal connections by cause, on a power-stage board (route_logic.py --stage power).

usage (from electronics/tools): .venv/bin/python ../layout/logic/diag.py POWER_BOARD FAILED_JSON
For each failed signal connection of FAILED_JSON (route-logic.json 'failed'), one search on the signal layers from the
pad to the rest of its net, with three obstacle sets:
  A  power copper as routed (tracks, field vias, supply drop vias) - no other signals
  B  A without any via (drop and field vias)
  C  pads, keepouts and reserved areas only
Cause: A passes -> congestion/order with other signals; A fails, B passes -> supply vias fence the escape;
B fails, C passes -> power tracks or hand-drawn copper close the channel; C fails -> placement (parts too close / pad unreachable).
"""
import sys, json, collections
sys.path.insert(0, '/home/sunil/git/oddstride/electronics/tools'); sys.path.insert(0, '/home/sunil/git/oddstride/electronics/layout/logic')
import route as R, route_logic as RL
from common import *
from shapely.geometry import Polygon

c = Contract(RL.E/'logic'); b = pcb.LoadBoard(sys.argv[1])
failed = [f for f in json.load(open(sys.argv[2]))['failed'] if isinstance(f.get('net'), str) and f.get('ref')]
byn = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads(): byn[p.GetNetname()].append(p)
tracks = list(b.GetTracks())

def engine(keep):
    gone = [t for t in tracks if not keep(t)]
    for t in gone: b.Remove(t)
    eng = R.Engine(c, b)
    for t in gone: b.Add(t)
    for l, poly in RL.TRACK_KEEPOUT: eng.poly(Polygon(poly), -1, l, 0, kind=4)
    for net, poly, pr, nv, reserve in RL.HAND:
        if reserve: eng.poly(Polygon(poly), b.FindNet(net).GetNetCode(), RL.F, c.classes[net]['clearance'])
    for net, poly in RL.BLADE: eng.poly(Polygon(poly), b.FindNet(net).GetNetCode(), RL.F, .16)
    return eng

engs = {'A': engine(lambda t: True), 'B': engine(lambda t: t.Type() != pcb.PCB_VIA_T), 'C': engine(lambda t: False)}
cause = {'A': 'congestion with other signals (order)', 'B': 'supply vias fence the escape', 'C': 'power tracks / hand copper close the channel', None: 'placement: pad unreachable on the signal layers'}
out = []
for f in failed:
    net = f['net']; code = b.FindNet(net).GetNetCode(); nc = c.classes[net]
    src = [p for p in byn[net] if p.GetParentFootprint().GetReference() == f['ref'] and p.GetNumber() == str(f['pad'])]
    if not src: continue
    others = [p for p in byn[net] if p not in src]
    res = None
    for k in 'ABC':
        eng = engs[k]; tgt = set()
        for p in others: tgt |= eng.seeds(p, RL.SIGNAL_LAYERS)
        path, reason = RL.search(eng, code, nc, eng.seeds(src[0], RL.SIGNAL_LAYERS), tgt, RL.SIGNAL_LAYERS, limit=6_000_000)
        if path: res = k; break
    out.append(dict(net=net, pad=f"{f['ref']}.{f['pad']}", xy=[round(mm(v), 1) for v in (src[0].GetPosition().x, src[0].GetPosition().y)], passes_with=res, cause=cause[res]))
    print(f"{net:28s} {f['ref']}.{f['pad']:4s} {out[-1]['xy']}  {res or '-'}  {cause[res]}", flush=True)
json.dump(out, open('/home/sunil/git/oddstride/electronics/tools/out/logic/diag.json', 'w'), indent=1)
print(collections.Counter(o['cause'] for o in out))
