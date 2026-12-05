"""Board 2 copper repair after copper_pdn2.py: reconnects what KiCad DRC still reports as unconnected.
Ground pads whose F.Cu fill island has no via get a via (in the pad when nothing else fits; the board is
6-layer, so filled and capped via-in-pad is the standard JLCPCB process). Open signal pairs from
routing-drc.json are searched again item to item with the same A* engine. Nothing is removed.
usage: repair_pdn2.py [--rounds N]"""
import sys, os, math, time, json, argparse, subprocess
import ctypes as ct
TOOLS = '/home/sunil/git/oddstride/electronics/tools'
sys.path.insert(0, TOOLS); os.chdir(TOOLS)
from pathlib import Path
from common import *
import route as R
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
from shapely.prepared import prep
ap = argparse.ArgumentParser(); ap.add_argument('--rounds', type=int, default=2); A = ap.parse_args()
c = Contract(Path('../pdn2'))
GROUNDS = ('LOGIC_GND', 'PWR_GND'); SAFE = .05

def drc():
    out = c.out / 'routing-drc.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all', '-o', str(out), str(c.pcb)], capture_output=True)
    return json.loads(out.read_text())

def engine(b):
    eng = R.Engine(c, b)
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetAssignedPriority() <= 1: continue   # soft fills reflow; hard pours are obstacles
        for li, l in enumerate(LAYERS):
            if z.IsOnLayer(l):
                g = shape(z.GetFilledPolysList(l))
                if not g.is_empty: eng.poly(g, z.GetNetCode(), li, c.classes[z.GetNetname()]['clearance'], kind=4 if li in (1, 2, 3, 4) else 0)
    eng.lib.router_set_safety.argtypes = [ct.c_void_p, ct.c_double]; eng.lib.router_set_safety(eng.ptr, SAFE)
    return eng

def search(eng, code, nc, src, tgt, mask, big=False):
    nc = dict(nc, clearance=nc['clearance'] - SAFE * R.GRID)
    sa = (ct.c_int * (len(src) * 3))(*[v for p in sorted(src) for v in p]); ta = (ct.c_int * (len(tgt) * 3))(*[v for p in sorted(tgt) for v in p])
    res = (ct.c_int * (300000 * 3))(); ex = ct.c_int()
    for padding in (2.5, 8, 150):
        n = eng.lib.router_search(eng.ptr, code, -1, nc['width'], nc['clearance'], nc['via'], nc['drill'], sa, len(src), ta, len(tgt), mask,
                                  nc.get('via_cost_mm', 2.5), (60_000_000 if big else 8_000_000), (100 if big else 30), padding, res, 300000, ct.byref(ex))
        if n > 0: return [tuple(res[3 * i + j] for j in range(3)) for i in range(n)], None
    return None, {0: 'no legal path', -1: 'expansion limit', -2: 'search time limit', -3: 'path capacity'}.get(n, str(n))

def esc(b, eng, pad, net, via=None):
    """Pad escape for a boxed-in pad: shortest F.Cu stub (any direction) ending in a via, both checked against everything placed so far."""
    nc = c.classes[net]; code = b.FindNet(net).GetNetCode(); w = nc['width']; vd, vh = via or (.6, .3); clr = nc['clearance'] - SAFE * R.GRID
    x, y = mm(pad.GetPosition().x), mm(pad.GetPosition().y)
    for L in (.45, .55, .65, .8, 1.0, 1.25, 1.5, 1.8, 2.2):
        for ang in range(0, 360, 15):
            e = (round(x + L * math.cos(math.radians(ang)), 3), round(y + L * math.sin(math.radians(ang)), 3))
            if not eng.clear(code, 0, w, clr, (x, y), e): continue
            if not eng.lib.router_clear_via(eng.ptr, code, vd, clr, vh, e[0], e[1]): continue
            t = pcb.PCB_TRACK(b); t.SetStart(vec(x, y)); t.SetEnd(vec(*e)); t.SetLayer(pcb.F_Cu); t.SetWidth(nm(w)); t.SetNet(b.FindNet(net)); b.Add(t); eng.add_track(t)
            v = pcb.PCB_VIA(b); v.SetPosition(vec(*e)); v.SetWidth(nm(vd)); v.SetDrill(nm(vh)); v.SetNet(b.FindNet(net)); b.Add(v); eng.add_track(v)
            log['vias'].append((pad.GetParentFootprint().GetReference(), pad.GetNumber(), e[0], e[1], vd, f'stub {L} mm')); return True
    return False

def group_cells(b, item, eng, mask):
    """Cells of every track, via and pad galvanically joined to item (the router may start anywhere on it)."""
    n = item.GetNetCode(); objs = [t for t in b.GetTracks() if t.GetNetCode() == n] + [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == n]
    def lay(o):
        if isinstance(o, pcb.PAD): return {li for li, l in enumerate(LAYERS) if o.IsOnLayer(l)}
        return set(range(6)) if o.Type() == pcb.PCB_VIA_T else {LAYERS.index(o.GetLayer())}
    def geo(o): return unary_union([pad_shape(o, l) for l in LAYERS if o.IsOnLayer(l)]) if isinstance(o, pcb.PAD) else tgeo(o)
    G = [geo(o) for o in objs]; L = [lay(o) for o in objs]
    start = next(i for i, o in enumerate(objs) if o.m_Uuid.AsString() == item.m_Uuid.AsString()); seen = {start}; todo = [start]
    while todo:
        i = todo.pop()
        for j in range(len(objs)):
            if j not in seen and L[i] & L[j] and G[i].intersects(G[j]): seen.add(j); todo.append(j)
    out = set()
    for i in seen: out |= cells(objs[i], eng, mask)
    return {q for q in out if mask & (1 << q[2])}

def cells(item, eng, mask):
    if isinstance(item, pcb.PAD): return eng.seeds(item, mask)
    if item.Type() == pcb.PCB_VIA_T:
        q = item.GetPosition(); return {(round(mm(q.x) / R.GRID), round(mm(q.y) / R.GRID), li) for li in range(6) if mask & (1 << li)}
    li = LAYERS.index(item.GetLayer()); a = (mm(item.GetStart().x), mm(item.GetStart().y)); d = (mm(item.GetEnd().x), mm(item.GetEnd().y))
    n = max(1, int(math.dist(a, d) / R.GRID))
    return {(round((a[0] + (d[0] - a[0]) * i / n) / R.GRID), round((a[1] + (d[1] - a[1]) * i / n) / R.GRID), li) for i in range(n + 1)}

log = dict(vias=[], routed=[], failed=[], hand=[])
FANBOX = box(44.6, 14.2, 53.6, 20.0)
FANNETS = {'PDN_ISO_3V3_IN', 'FAN1_TACH_IC', 'FAN2_TACH_IC', 'FAN1_DRV', 'FAN2_DRV', 'PDN_ISOB_I2C_SDA', 'PDN_ISOB_I2C_SCL'}
STAGES = [(1, 79.5, 20.5), (2, 79.5, 39.8)]
def tgeo(t):
    if t.Type() == pcb.PCB_VIA_T: return Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    return LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
def hand(b):
    """Hand-routed fixes on the copper_pdn2.py result (run once).
    Fan controller: the 3V3 router tree wrapped the north and west pin rows and a ground dogbone sat in the
    east escape, boxing in pins 4, 18, 20, 22, 23; clear those nets inside the chip box and pre-join the 3V3 pins
    on short pad-end straps so the signal pins escape first. Stage ISN stubs: diagonal moved down 0.45 mm to clear pin 22."""
    if any(t.GetNetname() == 'PDN_ISO_3V3_IN' and t.Type() != pcb.PCB_VIA_T and math.dist((mm(t.GetStart().x), mm(t.GetStart().y)), (45.75, 16.8)) < 1e-3 and math.dist((mm(t.GetEnd().x), mm(t.GetEnd().y)), (45.75, 17.55)) < 1e-3 for t in b.GetTracks()): return
    for t in list(b.GetTracks()):
        g = tgeo(t); n = t.GetNetname()
        if n in FANNETS and g.intersects(FANBOX): b.RemoveNative(t); log['hand'].append(('removed', n))
        elif n == 'LOGIC_GND' and (g.distance(Point(51.5, 16.8)) < .45 or g.intersects(box(51.5, 17.3, 52.5, 20.2))): b.RemoveNative(t); log['hand'].append(('removed', n))
        for k, X, Y in STAGES:
            if n == f'PDN_PD{k}_ISN' and t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu and g.intersects(box(X + .8, Y + 2.3, X + 1.6, Y + 3.8)):
                b.RemoveNative(t); log['hand'].append(('removed', n))
    eh = engine(b)
    def ok_t(n, w, a, d):
        code = b.FindNet(n).GetNetCode(); return bool(eh.clear(code, 0, w, c.classes[n]['clearance'] - SAFE * R.GRID, a, d))
    def T(n, w, a, d, force=False):   # force: a pad-row exit at the package's own 0.4 mm pitch (exactly 0.2 mm to both neighbours; KiCad DRC is the judge)
        if not force and not ok_t(n, w, a, d): log['hand'].append(('SKIPPED track', n, a, d)); return False
        t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(pcb.F_Cu); t.SetWidth(nm(w)); t.SetNet(b.FindNet(n)); b.Add(t); eh.add_track(t)
        log['hand'].append(('track', n, a, d)); return True
    def V(n, x, y):
        code = b.FindNet(n).GetNetCode()
        if not eh.lib.router_clear_via(eh.ptr, code, .6, c.classes[n]['clearance'] - SAFE * R.GRID, .3, x, y): log['hand'].append(('SKIPPED via', n, x, y)); return False
        v = pcb.PCB_VIA(b); v.SetPosition(vec(x, y)); v.SetWidth(nm(.6)); v.SetDrill(nm(.3)); v.SetNet(b.FindNet(n)); b.Add(v); eh.add_track(v); log['hand'].append(('via', n, x, y)); return True
    P = lambda n, pts, nf=0: [T(n, .2, pts[i], pts[i + 1], force=i < nf) for i in range(len(pts) - 1)]
    T('PDN_ISO_3V3_IN', .2, (45.75, 16.8), (45.75, 17.55))                       # west pins 1-3 strap on the pad ends
    for x in (47.2, 47.6, 48.0): T('PDN_ISO_3V3_IN', .2, (x, 15.65), (x, 15.35))  # north pins 25-27 straps
    P('PDN_ISO_3V3_IN', [(48.0, 15.35), (46.2, 15.35), (45.75, 15.8), (45.75, 16.8)])
    P('PDN_ISO_3V3_IN', [(50.35, 16.8), (50.6, 16.8), (50.6, 15.2), (52.98, 15.2), (52.98, 15.6)])   # pin 21 over the top to C_EMC2302_DEC pad 1
    # fan controller east bus (0.4 mm pitch): TACH2 turns first, DRV2 to a via, TACH1 on F.Cu to Q_FAN_T_1, DRV1 to a via
    P('FAN2_TACH_IC', [(50.35, 18.4), (50.65, 18.4), (50.65, 19.9)], 2); V('FAN2_TACH_IC', 50.65, 20.2); T('FAN2_TACH_IC', .2, (50.65, 19.9), (50.65, 20.2))
    P('FAN2_DRV', [(50.35, 18.0), (51.25, 18.0), (51.25, 18.75)], 1)
    for q in [(51.25, 19.05), (51.25, 19.2), (51.3, 19.35), (51.25, 19.5), (51.35, 19.65)]:
        if V('FAN2_DRV', *q): T('FAN2_DRV', .2, (51.25, 18.75), q, force=True); break
    P('FAN1_TACH_IC', [(50.35, 17.6), (52.0, 17.6), (52.0, 19.95), (55.36, 19.95)], 1)   # Q_FAN_T_1 moved 1.5 mm east; the GND via that sat at (52.47, 18.07) is removed above
    P('FAN1_DRV', [(50.35, 17.2), (52.4, 17.2)], 1); V('FAN1_DRV', 52.4, 17.0); T('FAN1_DRV', .2, (52.4, 17.2), (52.4, 17.0))
    # north I2C pins straight up to vias; west SDA up-left to a via
    P('PDN_ISOB_I2C_SCL', [(48.8, 15.65), (48.8, 14.3)]); V('PDN_ISOB_I2C_SCL', 48.8, 14.3)
    P('PDN_ISOB_I2C_SDA', [(49.2, 15.65), (49.2, 15.3), (49.6, 14.9), (49.75, 14.5)], 2); V('PDN_ISOB_I2C_SDA', 49.75, 14.5)
    P('PDN_ISOB_I2C_SDA', [(45.65, 18.0), (45.2, 18.0), (44.9, 17.7), (44.9, 17.4)]); V('PDN_ISOB_I2C_SDA', 44.9, 17.4)
    for k, X, Y in STAGES:   # ISN pin 21 to its via clear of pin 22
        P(f'PDN_PD{k}_ISN', [(X + 1.0, Y + 2.38), (X + 1.0, Y + 2.85), (X + 1.3, Y + 3.15), (X + 1.3, Y + 3.75)])
FIRST = ('FAN1_DRV', 'FAN2_DRV', 'FAN1_TACH_IC', 'FAN2_TACH_IC', 'PDN_ISOB_I2C_SDA', 'PDN_ISOB_I2C_SCL', 'PDN_PD1_PS', 'PDN_PD2_PS', 'PDN_PD1_ICOMP', 'PDN_PD2_ICOMP')
for rnd in range(A.rounds):
    b = pcb.LoadBoard(str(c.pcb))
    pass
    R.fill(b); eng = engine(b)
    # 1. ground islands without a via
    for n in GROUNDS:
        code = b.FindNet(n).GetNetCode(); nc = c.classes[n]
        fz = unary_union([shape(z.GetFilledPolysList(pcb.F_Cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(pcb.F_Cu)])
        holes = [Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetCode() == code]
        holes += [Point(mm(p.GetPosition().x), mm(p.GetPosition().y)) for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == code and p.GetAttribute() == pcb.PAD_ATTRIB_PTH]
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetCode() != code or p.GetAttribute() == pcb.PAD_ATTRIB_PTH or not p.IsOnLayer(pcb.F_Cu): continue
                sh = pad_shape(p, pcb.F_Cu)
                isl = unary_union([g for g in getattr(fz, 'geoms', [fz]) if g.intersects(sh)] + [sh])
                # tracks of the net touching the pad extend the island
                for t in b.GetTracks():
                    if t.GetNetCode() == code and t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu:
                        seg = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
                        if seg.intersects(isl): isl = isl.union(seg)
                if any(isl.buffer(.05).contains(h) for h in holes): continue
                x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
                inner = isl.buffer(-(nc['via'] / 2 + .02)); pts = [(x, y)]
                if not inner.is_empty:
                    x0, y0, x1, y1 = inner.bounds; pi = prep(inner)
                    pts += sorted([(x0 + i * .1, y0 + j * .1) for i in range(int((x1 - x0) / .1) + 1) for j in range(int((y1 - y0) / .1) + 1)
                                   if pi.contains(Point(x0 + i * .1, y0 + j * .1))], key=lambda q: math.dist(q, (x, y)))
                # class via first; a 0.6/0.3 via (the board minimum) only where the class via does not fit
                for (vx, vy), (vd, vh) in [(q, s_) for s_ in ((nc['via'], nc['drill']), (.6, .3)) for q in pts]:
                    if eng.lib.router_clear_via(eng.ptr, code, vd, nc['clearance'] - SAFE * R.GRID, vh, vx, vy):
                        v = pcb.PCB_VIA(b); v.SetPosition(vec(vx, vy)); v.SetWidth(nm(vd)); v.SetDrill(nm(vh)); v.SetNet(b.FindNet(n))
                        b.Add(v); eng.add_track(v); holes.append(Point(vx, vy))
                        log['vias'].append((f.GetReference(), p.GetNumber(), round(vx, 2), round(vy, 2), vd, 'in pad' if sh.contains(Point(vx, vy)) else 'island'))
                        break
                else:
                    if not esc(b, eng, p, n, (nc['via'], nc['drill'])) and not esc(b, eng, p, n): log['failed'].append((n, f.GetReference(), p.GetNumber(), 'no via spot'))
    # 2. open signal pairs
    R.fill(b); pcb.SaveBoard(str(c.pcb), b); d = drc()
    items = {}
    for f in b.GetFootprints():
        for p in f.Pads(): items[p.m_Uuid.AsString()] = p
    for t in b.GetTracks(): items[t.m_Uuid.AsString()] = t
    order = sorted(d['unconnected_items'], key=lambda u: (min([i for i, n in enumerate(FIRST) if f'[{n}]' in u['items'][0]['description']] or [50 if '[PDN_ISO_3V3_IN]' in u['items'][0]['description'] else 20])))
    for u in order:
        it = [items.get(i['uuid']) for i in u['items']]
        if None in it: continue
        name = it[0].GetNetname()
        if name in GROUNDS or name not in c.classes: continue
        nc = c.classes[name]; code = b.FindNet(name).GetNetCode()
        for mask in (37,):
            src, tgt = group_cells(b, it[0], eng, mask), group_cells(b, it[1], eng, mask)
            path, why = search(eng, code, nc, src, tgt, mask) if src and tgt else (None, 'no cells')
            if path: R.lay(b, eng, name, nc, path, []); log['routed'].append((name, u['items'][0]['description'][:40], mask)); break
        else:
            for k in (0, 1):   # boxed-in pad: escape stub + via, then search again with a larger budget
                if not isinstance(it[k], pcb.PAD) or not esc(b, eng, it[k], name): continue
                src, tgt = group_cells(b, it[0], eng, 37), group_cells(b, it[1], eng, 37)
                path, why = search(eng, code, nc, src, tgt, 37, big=True)
                if path: R.lay(b, eng, name, nc, path, []); log['routed'].append((name, u['items'][0]['description'][:40], 'escape')); break
            else:
                path, why = search(eng, code, nc, group_cells(b, it[0], eng, 37), group_cells(b, it[1], eng, 37), 45, big=True) if why in ('expansion limit', 'search time limit') else (None, why)
                if path: R.lay(b, eng, name, nc, path, []); log['routed'].append((name, u['items'][0]['description'][:40], 'big')); continue
                log['failed'].append((name, u['items'][0]['description'][:50], u['items'][1]['description'][:50], why))
    eng.close(); R.fill(b); pcb.SaveBoard(str(c.pcb), b)
d = drc()
log['unconnected'] = len(d['unconnected_items']); log['errors'] = sum(v['severity'] == 'error' for v in d['violations'])
log['dangling'] = [(v['items'][0]['description'][:40], v['items'][0]['pos']) for v in d['violations'] if v['type'] == 'via_dangling']
dump(c.out / 'repair.json', log)
print('vias', len(log['vias']), 'routed', len(log['routed']), 'failed', len(log['failed']), 'unconnected', log['unconnected'], 'errors', log['errors'], 'dangling', len(log['dangling']))
for f in log['failed']: print('FAILED', f)
