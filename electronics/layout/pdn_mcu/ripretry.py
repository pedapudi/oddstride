#!/usr/bin/env python3
"""Rip up and retry for the pdn_mcu router finisher (route.py --open-from has no rip-up).

For each unconnected pair in a KiCad DRC report whose first item is a pad (or a track end), remove the copper that
was added for pdn_mcu (tracks and vias not present, same net, layer and ends, on the analog board out/pdn/pdn.kicad_pcb)
of other signal nets within RADIUS of that item (and of the far item when it is a pad), route that pair alone, then route everything left open, the ripped
nets included. An attempt that does not lower the count of open links plus errors is undone (the board before it is
restored), so a run never leaves the board worse than it found it. Pour and plane nets are never ripped. Copper inherited from the analog core is never ripped, so the
power layout that layout/pdn_mcu/measure.py compares stays as it was.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/ripretry.py [radius_mm] [nets,...]
"""
import json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
T = E / 'tools'
sys.path[:0] = [str(T)]
from common import Contract, pcb, fill
from shapely.geometry import LineString, Point

mm = pcb.ToMM
W = T / 'out/pdn_mcu/build-work'


def key(t):
    if t.Type() == pcb.PCB_VIA_T: return (t.GetNetname(), 'via', round(mm(t.GetPosition().x), 2), round(mm(t.GetPosition().y), 2))
    e = sorted([(round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)), (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2))])
    return (t.GetNetname(), t.GetLayer(), *e)


def drc(c, out):
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all', '-o', str(out), str(c.pcb)],
                   capture_output=True)
    return json.loads(out.read_text())


def route(rep, seconds):
    p = W / 'ripretry-open.json'; p.write_text(json.dumps(rep))
    r = subprocess.run([str(T / '.venv/bin/python'), 'route.py', '../pdn_mcu', '--open-from', str(p), '--seconds', str(seconds)],
                       cwd=T, capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l.startswith('UNROUTED')]


def main():
    radius = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5
    only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
    c = Contract(E / 'pdn_mcu')
    analog = {key(t) for t in pcb.LoadBoard(str(T / 'out/pdn/pdn.kicad_pcb')).GetTracks()}
    keep = {n for n, v in c.classes.items() if v['method'] in ('pour', 'plane')}
    rep = drc(c, W / 'ripretry-drc.json')
    for u in list(rep['unconnected_items']):
        it = u['items'][0]
        if not any(i['uuid'] == it['uuid'] for v in rep['unconnected_items'] for i in v['items']): continue   # joined meanwhile
        net = it['description'].split('[')[1].split(']')[0] if '[' in it['description'] else ''
        if (net in keep and not it['description'].startswith('Pad')) or (only and net not in only): continue   # pour pads: rip round them too
        before = len(rep['unconnected_items']) + sum(v['severity'] == 'error' for v in rep['violations'])
        shutil.copyfile(c.pcb, W / 'ripretry-before.kicad_pcb')
        b = pcb.LoadBoard(str(c.pcb))
        here = Point(it['pos']['x'], it['pos']['y']).buffer(radius)
        far = u['items'][1]
        if far['description'].startswith(('Pad', 'PTH pad')):   # a boxed-in far pad blocks the search as much as the near one
            here = here.union(Point(far['pos']['x'], far['pos']['y']).buffer(radius))
        n = 0
        for t in list(b.GetTracks()):
            if t.GetNetname() in keep or t.GetNetname() == net or key(t) in analog: continue
            g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) if t.Type() == pcb.PCB_VIA_T else \
                LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
            if g.intersects(here): b.RemoveNative(t); n += 1
        fill(b); pcb.SaveBoard(str(c.pcb), b)
        one = drc(c, W / 'ripretry-drc.json')
        mine = [v for v in one['unconnected_items'] if any(i['uuid'] == it['uuid'] for i in v['items'])]
        fails = route(dict(unconnected_items=mine), 300) if mine else []
        print(net, it['description'][:40], 'ripped', n, 'alone:', 'ok' if not fails else 'failed', flush=True)
        rest = drc(c, W / 'ripretry-drc.json')
        route(rest, 400)
        rep = drc(c, W / 'ripretry-drc.json')
        after = len(rep['unconnected_items']) + sum(v['severity'] == 'error' for v in rep['violations'])
        if after >= before:
            shutil.copyfile(W / 'ripretry-before.kicad_pcb', c.pcb); rep = drc(c, W / 'ripretry-drc.json')
        print('  open now', len(rep['unconnected_items']), 'errors', sum(v['severity'] == 'error' for v in rep['violations']),
              '(kept)' if after < before else '(undone)', flush=True)


if __name__ == '__main__':
    main()
