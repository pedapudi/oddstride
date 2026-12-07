#!/usr/bin/env python3
"""Bring a routed pdn_mcu board in line with a changed netlist without re-placing or re-routing it.

1. Every pad takes its net from netlist.csv (build.padnet, so no-connect names match gen.py).
2. Copper that now touches a pad of another net is removed (it belonged to the pad's old net).
3. Tracks of the changed nets left dangling by step 2 are removed, repeatedly, from KiCad's DRC track_dangling list, so no stubs remain.
Then route.py --open-from joins the pads that changed.
usage (from electronics/tools, after gen.py): .venv/bin/python ../layout/pdn_mcu/sync_nets.py
"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, pad_shape, fill, LAYERS
from build import padnet
from shapely.geometry import LineString, Point

mm = pcb.ToMM


def main():
    c = Contract(E / 'pdn_mcu'); b = pcb.LoadBoard(str(c.pcb)); log = {'pads renetted': [], 'copper removed': 0, 'dangling removed': 0}
    pads = []; changed = set()
    for f in b.GetFootprints():
        ref = f.GetReference(); same = {}
        for p in f.Pads(): same.setdefault(p.GetNumber(), []).append(p)
        for num, ps in same.items():
            if (ref, num) not in c.pins: continue
            for k, p in enumerate(ps):
                n = padnet(c, b, ref, num, k, len(ps))
                if p.GetNetname() != n.GetNetname():
                    log['pads renetted'].append(f'{ref}.{num} {p.GetNetname()} -> {n.GetNetname()}'); changed |= {p.GetNetname(), n.GetNetname()}; p.SetNet(n)
                pads.append(p)
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_VIA_T:
            g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2); lays = LAYERS
        else:
            g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2); lays = [t.GetLayer()]
        if any(p.GetNetname() != t.GetNetname() and p.GetNetname() and any(p.IsOnLayer(l) and pad_shape(p, l).intersects(g) for l in lays) for p in pads
               if abs(mm(p.GetPosition().x) - g.centroid.x) < 6 and abs(mm(p.GetPosition().y) - g.centroid.y) < 6):
            b.RemoveNative(t); log['copper removed'] += 1
    fill(b); pcb.SaveBoard(str(c.pcb), b)
    out = c.out / 'build-work' / 'sync-drc.json'
    for _ in range(12):
        subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--severity-all', '-o', str(out), str(c.pcb)], capture_output=True)
        dang = {i['uuid'] for v in json.loads(out.read_text())['violations'] if v['type'] in ('track_dangling', 'via_dangling') for i in v['items']}
        b = pcb.LoadBoard(str(c.pcb)); n = 0
        for t in list(b.GetTracks()):
            if t.m_Uuid.AsString() in dang and t.GetNetname() in changed: b.RemoveNative(t); n += 1
        if not n: break
        log['dangling removed'] += n; fill(b); pcb.SaveBoard(str(c.pcb), b)
    print(json.dumps(log, indent=1))


if __name__ == '__main__':
    main()
