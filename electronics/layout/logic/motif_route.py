"""Freerouting pass for the module-cell motif (same method as finish_freeroute.py).

  python motif_route.py export <board.kicad_pcb> <job.dsn>
  python motif_route.py merge  <board.kicad_pcb> <job.ses> <out.kicad_pcb>

export: every existing track, via and footprint is locked; In1 and In4 are typed as power layers so the
        router only drops ground vias into them; the committed clearances gain 15 um for DSN rounding;
        vias are kept out of the In1 reference envelope under the 480 Mbit/s pairs.
        The plane and pour nets lose their pin lists in the DSN, so the router treats those pins as fixed
        obstacles (motif_power.py and motif_fanout.py already joined them to their planes), and every
        non-plated slot gets a copper keepout on all layers (KiCad exports none for the module strap slots).
merge:  adds only the signal-net copper the session created (existing copper is kept as saved), drops any
        new segment on In1/In4, and refills the pours.
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb
from route_cuts import shield_for
from common import Contract
from shapely.geometry import Polygon
from shapely.ops import unary_union

HOLE_CLR = .3   # board minimum hole clearance

def signal_nets():
    c = Contract(HERE.parents[1]/'logic')
    return {n for n, r in c.classes.items() if r['method'] == 'track'}

def slot_keepouts(b):
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() != pcb.PAD_ATTRIB_NPTH: continue
            s = pcb.SHAPE_POLY_SET(); p.TransformHoleToPolygon(s, 0, 2000, pcb.ERROR_OUTSIDE)
            for i in range(s.OutlineCount()):
                o = s.Outline(i)
                out.append(Polygon([(pcb.ToMM(o.CPoint(j).x), pcb.ToMM(o.CPoint(j).y)) for j in range(o.PointCount())]).buffer(HOLE_CLR + .02))
    return unary_union(out)

def export(src, dsn, planes='In1.Cu,In4.Cu'):
    # planes: layers the router may not route on (the ground planes; a finishing pass also gives In3, the 3.3 V
    # plane, so new runs cannot cut pockets out of it)
    b = pcb.LoadBoard(src)
    for t in b.GetTracks(): t.SetLocked(True)
    for f in b.GetFootprints(): f.SetLocked(True)
    if not pcb.ExportSpecctraDSN(b, dsn): raise RuntimeError('DSN export failed')
    data = Path(dsn).read_text()
    for li in planes.split(','):
        data = data.replace(f'(layer {li}\n      (type signal)', f'(layer {li}\n      (type power)')
    data = re.sub(r'\(clearance (\d+(?:\.\d+)?)\)', lambda m: f'(clearance {float(m[1])+15:g})', data)
    regions = shield_for(b)
    guards = []
    for poly in getattr(regions, 'geoms', [regions]):
        pts = ' '.join(f'{1000*x:.1f} {-1000*y:.1f}' for x, y in poly.simplify(.008).exterior.coords)
        guards.append(f'    (via_keepout "" (polygon In1.Cu 0 {pts}))')
    slots = slot_keepouts(b)
    for poly in getattr(slots, 'geoms', [slots]):
        pts = ' '.join(f'{1000*x:.1f} {-1000*y:.1f}' for x, y in poly.simplify(.01).exterior.coords)
        for li in ('F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'B.Cu'):
            guards.append(f'    (keepout "" (polygon {li} 0 {pts}))')
    # Copper of the nets left out of the router (power lands, pin drops, small pad-connection pours) is invisible
    # to Freerouting, so its tracks cross and split it. Each small pour's filled copper becomes a keepout on its layer.
    # Large planes stay routable: a track through a plane only notches it.
    sig = signal_nets()
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() in sig or z.Outline().Area() / 1e12 > 600: continue
        for li in z.GetLayerSet().CuStack():
            fp = z.GetFilledPolysList(li)
            for i in range(fp.OutlineCount()):
                o = fp.Outline(i)
                poly = Polygon([(pcb.ToMM(o.CPoint(j).x), pcb.ToMM(o.CPoint(j).y)) for j in range(o.PointCount())]).simplify(.01)
                if poly.area < .05: continue
                pts = ' '.join(f'{1000*x:.1f} {-1000*y:.1f}' for x, y in poly.exterior.coords)
                guards.append(f'    (keepout "" (polygon {b.GetLayerName(li)} 0 {pts}))')
    data = data.replace('    (boundary', '\n'.join(guards) + '\n    (boundary', 1)
    def strip(m):   # an empty pin list stops Freerouting's network reader, so the whole entry goes
        return m[0] if m[1].strip('"') in sig else ''
    data = re.sub(r'\n\s*\(net ("[^"]*"|\S+)\s*\n\s*\(pins[^)]*\)\s*\n\s*\)', strip, data)
    Path(dsn).write_text(data)

def sig(t):
    r = lambda v: (round(v.x/1000), round(v.y/1000))
    if t.Type() == pcb.PCB_VIA_T: return ('v', r(t.GetPosition()), t.GetNetname())
    return ('t', t.GetLayer(), tuple(sorted([r(t.GetStart()), r(t.GetEnd())])), t.GetNetname())

def merge(src, ses, out, planes='In1.Cu,In4.Cu'):
    global PLANES; PLANES = planes.split(',')
    b = pcb.LoadBoard(src)
    have = {sig(t) for t in b.GetTracks()}
    routed = pcb.LoadBoard(src)
    if not pcb.ImportSpecctraSES(routed, ses): raise RuntimeError('SES import failed')
    added = dropped = 0; keep = signal_nets()
    for t in routed.GetTracks():
        if sig(t) in have or t.GetNetname() not in keep: continue
        if t.Type() != pcb.PCB_VIA_T and t.GetLayer() in (pcb.In1_Cu, pcb.In4_Cu, pcb.In3_Cu) and \
           b.GetLayerName(t.GetLayer()) in PLANES:
            dropped += 1; continue
        c = t.Duplicate(); c.SetNet(b.FindNet(t.GetNetname())); c.SetLocked(False); b.Add(c); added += 1
    print('added', added, 'dropped ground-plane segments', dropped)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(out, b)

def rip(src, out, nets):
    """Remove all copper of the named nets (comma list), for a finishing pass."""
    b = pcb.LoadBoard(src); names = set(nets.split(','))
    dead = [t for t in b.GetTracks() if t.GetNetname() in names]
    for t in dead: b.RemoveNative(t)
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(out, b); print('ripped', len(dead))

if __name__ == '__main__':
    {'export': export, 'merge': merge, 'rip': rip}[sys.argv[1]](*sys.argv[2:])
