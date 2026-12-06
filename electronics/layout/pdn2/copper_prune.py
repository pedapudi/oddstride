"""Remove copper that no longer connects anything after parts are deleted (shared by ext_outlet.py and usbpd).

A track end is anchored when it lies on a same-net pad, via, track body or filled zone of its layer.
A via is anchored when at least two of its layers reach same-net copper (a track body or zone fill over it), or it sits in a same-net pad.
Unanchored tracks and vias are removed repeatedly until none remain. Only the listed nets are touched.
"""
import pcbnew as pcb


def _layers(v):
    return [l for l in v.GetLayerSet().CuStack()]


def prune(b, nets, only=None, accuracy=1000):
    """Remove dangling tracks/vias on `nets`; `only` limits removal to these UUIDs. Returns the count removed."""
    removed = 0
    zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    while True:
        items = [t for t in b.GetTracks() if t.GetNetname() in nets]
        by_net = {}
        for t in items: by_net.setdefault(t.GetNetname(), []).append(t)
        pad_net = {}
        for p in pads:
            if p.GetNetname() in nets: pad_net.setdefault(p.GetNetname(), []).append(p)
        zone_net = {}
        for z in zones:
            if z.GetNetname() in nets: zone_net.setdefault(z.GetNetname(), []).append(z)
        dead = []
        for t in items:
            if only is not None and t.m_Uuid.AsString() not in only: continue
            n = t.GetNetname(); others = [o for o in by_net[n] if o is not t]
            if t.Type() == pcb.PCB_VIA_T:
                pos = t.GetPosition(); hit = set()
                if any(p.HitTest(pos) for p in pad_net.get(n, [])): continue
                for l in _layers(t):
                    if any(o.Type() != pcb.PCB_VIA_T and o.GetLayer() == l and o.HitTest(pos, t.GetWidth(l) // 2)
                           for o in others): hit.add(l)
                    elif any(z.IsOnLayer(l) and z.HitTestFilledArea(l, pos, accuracy) for z in zone_net.get(n, [])): hit.add(l)
                if len(hit) < 2: dead.append(t)
                continue
            l = t.GetLayer(); w = t.GetWidth() // 2
            for pt in (t.GetStart(), t.GetEnd()):
                ok = any(p.IsOnLayer(l) and p.HitTest(pt, w) for p in pad_net.get(n, [])) or \
                    any(o.Type() == pcb.PCB_VIA_T and o.HitTest(pt, w) for o in others) or \
                    any(o.Type() != pcb.PCB_VIA_T and o.GetLayer() == l and o.HitTest(pt, w) for o in others) or \
                    any(z.IsOnLayer(l) and z.HitTestFilledArea(l, pt, w) for z in zone_net.get(n, []))
                if not ok:
                    dead.append(t); break
        if not dead: return removed
        for t in dead: b.RemoveNative(t)
        removed += len(dead)
