"""Prepare the module-cell motif board for routing.

  python motif_prep.py <in.kicad_pcb> <out.kicad_pcb>

1. Place every cell (place_motif.plan()).
2. Lift fiducial 2; its old site is now under limb 1's recovery contacts. add_fiducials.py places it again
   after routing.
3. Rip up: all copper of the signal ('track') nets on moved parts and of +5V_AUX; any other track or via
   that now violates a moved pad; and the stubs that only served a moved pad's old position.
4. Delete the local pad-connection pours that served the old positions (small pours only; the planes and
   shared pours stay and refill).
"""
import sys, math
from pathlib import Path
from collections import defaultdict
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import Contract, pcb
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
import place_motif

mm = pcb.ToMM
KEEP_NETS = {'HUB1_UP_DM', 'HUB1_UP_DP', 'HUB_CASCADE2_DM', 'HUB_CASCADE2_DP',
             'USB_EXP1_DM', 'USB_EXP1_DP', 'USB_EXP2_DM', 'USB_EXP2_DP'}
SMALL_POUR = 600.0
# feeds of the old regulator and supervisor-battery sites; motif_power.py builds their replacements
OLD_FEEDS = {('+3V3_CLEAN', 'F.Cu', 175), ('+3V3_CLEAN', 'F.Cu', 222), ('+3V3_CLEAN', 'In3.Cu', 222),
             ('+3V3_CLEAN', 'In2.Cu', 95), ('LIPO_UPS_VBAT_BUS', 'F.Cu', 205), ('LIPO_UPS_VBAT_BUS', 'B.Cu', 205)}   # mm^2 outline; larger pours are shared feeds and stay

def poly(sp):
    out = []
    for i in range(sp.OutlineCount()):
        o = sp.Outline(i)
        out.append(Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]).buffer(0))
    return unary_union(out) if out else Polygon()

def courtyard(f):
    s = f.GetCourtyard(pcb.F_CrtYd)
    return poly(s) if s.OutlineCount() else Polygon()

def pad_layers(p):
    return [l for l in (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu) if p.IsOnLayer(l)]

def pad_poly(p, l):
    return poly(p.GetEffectivePolygon(l, pcb.ERROR_INSIDE))

def item_shape(t):
    if t.Type() == pcb.PCB_VIA_T:
        return Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu))/2)
    return LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth())/2)

def item_layers(t):
    if t.Type() == pcb.PCB_VIA_T:
        return {pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu}
    return {t.GetLayer()}

def pads_by_layer(fps):
    out = defaultdict(list)
    for f in fps:
        for p in f.Pads():
            for l in pad_layers(p): out[l].append((p.GetNetname(), pad_poly(p, l)))
    return out

def main(src, dst):
    b = pcb.LoadBoard(src)
    c = Contract(HERE.parents[1]/'logic')
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    pos = place_motif.plan()
    moved = set(pos)
    old_pads = pads_by_layer([fps[r] for r in moved])
    old_cy = unary_union([courtyard(fps[r]) for r in moved])
    for r, (x, y, t) in pos.items():
        fps[r].SetOrientationDegrees(t); fps[r].SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
    new_pads = pads_by_layer([fps[r] for r in moved])
    new_cy = unary_union([courtyard(fps[r]) for r in moved])
    log = defaultdict(list)
    zones = list(b.Zones())   # removing a drawing breaks later SWIG typing, so collect first and remove at the end
    drop = []

    # 2. fiducial 2
    for d in list(b.GetDrawings()):
        if d.GetLayer() in (pcb.F_Cu, pcb.F_Mask) and d.GetShape() == pcb.SHAPE_T_CIRCLE \
           and abs(mm(d.GetCenter().x) - 94.1) < .01 and abs(mm(d.GetCenter().y) - 9.55) < .01:
            drop.append(d); log['fiducial'].append(b.GetLayerName(d.GetLayer()))
    for z in zones:
        if z.GetIsRuleArea() and z.GetZoneName() == 'Fiducial 2 clearance': drop.append(z); log['fiducial'].append('rule area')

    # 3. rip-up
    rip = {n for f in (fps[r] for r in moved) for p in f.Pads() for n in [p.GetNetname()]
           if n and c.classes.get(n, {}).get('method') == 'track'} | {'+5V_AUX'}
    rip -= KEEP_NETS
    WHOLE = {'+5V_AUX'}   # rebuilt as a pour by motif_power.py
    gone = {}
    U = lambda t: t.m_Uuid.AsString()
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if n in WHOLE:
            gone[U(t)] = t; continue
        sh = item_shape(t)
        for l in item_layers(t):
            hit = [pn for pn, pp in new_pads[l] if pn != n and sh.distance(pp) < .17]
            if hit:
                if n in KEEP_NETS: log['FAST PAIR CONFLICT'].append((n, hit))
                else: gone[U(t)] = t; log['conflict'].append(n)
                break
            if any(pn == n and sh.intersects(pp) for pn, pp in old_pads[l]) and \
               not any(pn == n and sh.intersects(pp) for pn, pp in new_pads[l]):
                gone[U(t)] = t; log['old-pad stub'].append(n); break
    # leftover battery copper between the old contact site and the battery pours (motif_power.py rebuilds the feed)
    for t in b.GetTracks():
        if t.GetNetname() == 'LIPO_UPS_VBAT_BUS' and box(38, 40, 70, 82).contains(item_shape(t)):
            gone[U(t)] = t; log['old battery feed'].append(t.GetNetname())
    # old ground stitching vias inside the regulator's new 5 V input land (motif_power.py); the ground pour keeps its others
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'LOGIC_GND' and box(46.6, 98.6, 54.7, 104.7).contains(item_shape(t)):
            gone[U(t)] = t; log['stitch via'].append(t.GetNetname())
    # other nets' copper inside the new power lands of motif_power.py (on the land's layer; vias on any)
    from motif_power import LANDINGS
    for net, layer, _, P, _, _ in LANDINGS:
        for t in b.GetTracks():
            if t.GetNetname() != net and U(t) not in gone and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == layer) \
               and item_shape(t).intersects(P.buffer(.2)):
                gone[U(t)] = t; log['in new land'].append(t.GetNetname())
    # signal nets keep every remaining piece that still joins two or more of their pins; orphans and stubs go
    pads_now = pads_by_layer(list(fps.values()))
    for n in sorted(rip - WHOLE):
        items = [t for t in b.GetTracks() if t.GetNetname() == n and U(t) not in gone]
        if not items: continue
        shp = [(item_shape(t), item_layers(t)) for t in items]
        parent = list(range(len(items)))
        def find(i):
            while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
            return i
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                if shp[i][1] & shp[j][1] and shp[i][0].intersects(shp[j][0]): parent[find(i)] = find(j)
        mypads = [(l, pp) for l in pads_now for pn, pp in pads_now[l] if pn == n]
        comp = defaultdict(list)
        for i in range(len(items)): comp[find(i)].append(i)
        for members in comp.values():
            touched = {k for k, (l, pp) in enumerate(mypads) for i in members if l in shp[i][1] and shp[i][0].intersects(pp)}
            # pins of one footprint pad on several layers count once: key by the pad shape's centroid
            pins = {tuple(round(v, 2) for v in mypads[k][1].centroid.coords[0]) for k in touched}
            if len(pins) < 2:
                for i in members: gone[U(items[i])] = items[i]; log['orphan signal copper'].append(n)
    # prune stubs left dangling by the removals (segments only; vias in pours stay)
    def key(v): return (round(mm(v.x), 3), round(mm(v.y), 3))
    pad_pts = {(key(p.GetPosition()), l) for f in b.GetFootprints() for p in f.Pads() for l in pad_layers(p)}
    def ends():
        e = defaultdict(list)
        for t in b.GetTracks():
            if U(t) in gone: continue
            if t.Type() == pcb.PCB_VIA_T:
                for l in item_layers(t): e[(key(t.GetPosition()), l)].append(t)
            else:
                e[(key(t.GetStart()), t.GetLayer())].append(t); e[(key(t.GetEnd()), t.GetLayer())].append(t)
        return e
    frontier = set()
    for t in list(gone.values()):
        if t.Type() != pcb.PCB_VIA_T and t.GetNetname() not in rip:
            frontier |= {(key(t.GetStart()), t.GetLayer()), (key(t.GetEnd()), t.GetLayer())}
    for _ in range(50):
        e = ends(); nxt = set()
        for pt in frontier:
            items = e.get(pt, [])
            if len(items) == 1 and items[0].Type() != pcb.PCB_VIA_T and pt not in pad_pts:
                t = items[0]
                if t.GetNetname() in KEEP_NETS: continue
                gone[U(t)] = t; log['pruned'].append(t.GetNetname())
                for q in ((key(t.GetStart()), t.GetLayer()), (key(t.GetEnd()), t.GetLayer())):
                    if q != pt: nxt.add(q)
        if not nxt: break
        frontier = nxt

    # 4. local pours of the old positions
    unmoved = pads_by_layer([f for r, f in fps.items() if r not in moved])
    for z in zones:
        if z.GetIsRuleArea(): continue
        zp = poly(z.Outline())
        n = z.GetNetname()
        if (n, b.GetLayerName(z.GetFirstLayer()), z.GetAssignedPriority()) in OLD_FEEDS:
            drop.append(z); log['pour'].append(f'{n}@{b.GetLayerName(z.GetFirstLayer())} old feed')
            ends_at = {key(t.GetStart()) for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and U(t) not in gone} | \
                      {key(t.GetEnd()) for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T and U(t) not in gone}
            for t in b.GetTracks():
                if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == n and U(t) not in gone and \
                   zp.contains(item_shape(t).centroid) and key(t.GetPosition()) not in ends_at:
                    gone[U(t)] = t; log['feed via'].append(n)
            continue
        if zp.area > SMALL_POUR or zp.intersection(old_cy).area < .05: continue
        # a pour stays while it still touches an unmoved pad, or a kept track or via, of its own net
        serves = any(pn == n and zp.intersects(pp) for l in z.GetLayerSet().Seq() for pn, pp in unmoved[l]) or \
                 any(t.GetNetname() == n and U(t) not in gone and zp.intersects(item_shape(t)) and
                     (item_layers(t) & set(z.GetLayerSet().Seq())) for t in b.GetTracks())
        if serves: continue
        drop.append(z); log['pour'].append(f'{n}@{b.GetLayerName(z.GetFirstLayer())} {[round(v,1) for v in zp.bounds]}')

    for t in list(gone.values()) + drop: b.Remove(t)
    pcb.SaveBoard(dst, b)
    for k, v in log.items():
        if k in ('conflict', 'old-pad stub', 'pruned', 'feed via', 'old battery feed', 'stitch via', 'orphan signal copper', 'in new land'):
            cnt = defaultdict(int)
            for n in v: cnt[n] += 1
            print(k, len(v), dict(cnt))
        else:
            print(k, len(v)); [print('   ', x) for x in v]
    print('ripped nets', len(rip), 'items removed', len(gone))

if __name__ == '__main__':
    main(*sys.argv[1:3])
