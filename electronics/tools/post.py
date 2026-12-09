#!/usr/bin/env python3
"""Post-layout checks computed from the routed copper of a six-layer KiCad 9 board.

post.py <board> [--spec spec.json] [--pcb file.kicad_pcb] [--out post.json]

<board> is a contract folder (as for gen.py/route.py), an out/<name> folder, or a
.kicad_pcb file. Zones are refilled in memory and never saved. Checks: DC drop,
current density and via current (resistive grid solve), copper temperature rise
(2-D board model), series battery-to-outlet drop, isolation distance, switching
loop area, supply impedance and differential pairs. The spec schema is in SPEC_DOC.
"""
from __future__ import annotations
import argparse, fnmatch, json, math, os, re, sys, time
os.environ.setdefault('OMP_NUM_THREADS', '3'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '3')
from pathlib import Path
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from scipy.sparse.csgraph import connected_components, dijkstra
import shapely, shapely.ops
from PIL import Image, ImageDraw
from common import *  # pcb, LAYERS, LAYER_NAMES, shape, pad_shape, mm, nm, fill, dump, Contract, ROOT

RHO20 = 1.72e-8           # ohm m, copper at 20 C
ALPHA = 0.0039            # 1/K
MU0 = 4e-7*math.pi
K_CU = 385.0              # W/m K
PX_MM = 0.025             # raster sub-sample pitch
CONTACT = 20.0            # terminal and via-ring contact links, in squares^-1 of the local sheet
SPEC_DOC = '''{
 "temperature_c": 100, "ambient_c": 40, "cell_mm": 0.2, "plating_um": 18,
 "via_limits_a": {"0.3": 2.0, "0.4": 3.0},
 "dc": [{"net": "VBAT", "paths": [{"name": "in", "source": ["J1.1"],
         "sink": ["Q1.5", "Q2.*"], "amps": 100, "source_split": "shared", "sink_split": "shared"}]}],
 "series": [{"name": "battery-outlet", "amps": 100, "volts": 18,
             "chain": [{"path": "in"}, {"ref": "F1", "ohm": 0.0005}, {"path": "out", "amps": 50}]}],
 "thermal": {"cell_mm": 0.5, "h_w_m2k": 10, "k_fr4": 0.3, "max_rise_c": 30,
             "sources": [{"ref": "Q1", "w": 1.5}, {"rect_mm": [x0, y0, x1, y1], "w": 0.5}],
             "heatsinks": [{"rect_mm": [x0, y0, x1, y1], "k_per_w": 2.0}]},
 "isolation": [{"name": "CAN", "a": ["A_*"], "b": ["B_*"], "rect_mm": [x0, y0, x1, y1],
                "min_mm": 3.5, "min_through_mm": 3.5}],
 "loops": [{"name": "buck", "pads": ["C1.1", "U1.2", "U1.3", "C1.2"], "width_mm": 1.0, "max_nh": 5}],
 "rails": [{"name": "5V", "net": "+5V", "ref_net": "GND", "load": ["U1.3"], "target_ohm": 0.05,
            "f_min_hz": 1e3, "f_max_hz": 1e8, "auto_caps": true,
            "caps": ["C5", {"ref": "C6", "c_f": 1e-5, "esr_ohm": 0.005, "esl_h": 5e-10}],
            "source": {"r_ohm": 0.01, "l_h": 1e-8}}],
 "pairs": [{"name": "CAN", "nets": ["CANH", "CANL"], "ref_nets": ["*GND*"], "coupled_max_gap_mm": 0.5,
            "target_ohm": 120, "tolerance": 0.1, "max_skew_mm": 1.0}]
}'''


# ---------------------------------------------------------------- stackup
def sexp(text):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', text)
    stack = [[]]
    for t in toks:
        if t == '(': stack.append([])
        elif t == ')':
            v = stack.pop(); stack[-1].append(v)
            if len(stack) == 1: break
        else: stack[-1].append(t.strip('"'))
    return stack[0][0]


def stackup(path):
    """Copper thickness, layer z and dielectric (thickness, epsilon_r) read from the board file."""
    text = Path(path).read_text()
    cu = {}; z = 0.0; diel = []; order = []
    i = text.find('(stackup')
    if i >= 0:
        for item in sexp(text[i:])[1:]:
            if not isinstance(item, list) or item[0] != 'layer': continue
            d = {x[0]: x[1:] for x in item[2:] if isinstance(x, list)}
            typ = d.get('type', [''])[0]; th = float(d.get('thickness', [0])[0] or 0)
            if typ == 'copper':
                cu[item[1]] = (z, th); order.append(item[1]); z += th
            elif 'mask' in typ.lower() or 'silk' in typ.lower() or 'paste' in typ.lower(): continue
            else:
                diel.append((len(order), th, float(d.get('epsilon_r', [4.4])[0]))); z += th
    source = 'board file'
    if order == ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu']:
        # Four copper layers: In3/In4 become empty zero-thickness slots at In2's
        # lower face, so the In2-B dielectric sits next to B.Cu. Six-layer boards are unchanged.
        z2 = cu['In2.Cu'][0] + cu['In2.Cu'][1]
        cu['In3.Cu'] = cu['In4.Cu'] = (z2, 0.0)
        diel = [(k if k < 3 else 5, th, e) for k, th, e in diel]
        order = list(LAYER_NAMES); source = 'board file, four copper layers'
    elif order == ['F.Cu', 'B.Cu']:
        # Two copper layers: In1-In4 become empty zero-thickness slots at F.Cu's lower face, so the one
        # dielectric sits next to B.Cu. Four- and six-layer boards are unchanged.
        z1 = cu['F.Cu'][0] + cu['F.Cu'][1]
        for n in ('In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu'): cu[n] = (z1, 0.0)
        diel = [(5, th, e) for k, th, e in diel]
        order = list(LAYER_NAMES); source = 'board file, two copper layers'
    if [n for n in LAYER_NAMES] != order:
        source = 'default (board stackup missing or not six layers)'
        cu = {}; z = 0.0; diel = []
        for k, n in enumerate(LAYER_NAMES):
            th = .07 if k in (0, 5) else .035; cu[n] = (z, th); z += th
            if k < 5: diel.append((k + 1, [.18, .4, .14, .4, .18][k], 4.4)); z += [.18, .4, .14, .4, .18][k]
    t = np.array([cu[n][1] for n in LAYER_NAMES])
    ztop = np.array([cu[n][0] for n in LAYER_NAMES]); zmid = ztop + t/2
    gap = np.zeros(5); eps = np.zeros(5)
    for k in range(5):
        parts = [(th, e) for (after, th, e) in diel if after == k + 1]
        gap[k] = sum(p[0] for p in parts)
        eps[k] = sum(p[0]*p[1] for p in parts)/gap[k] if gap[k] > 0 else 4.4
    return dict(t_mm=t, ztop=ztop, zmid=zmid, gap_mm=gap, eps=eps, thickness_mm=float(z), source=source)


# ---------------------------------------------------------------- board geometry
class Board:
    def __init__(self, path, cell_mm):
        self.path = Path(path)
        t0 = time.time()
        self.b = pcb.LoadBoard(str(path))
        fill(self.b)                                  # in memory only; never saved
        self.fill_s = time.time() - t0
        self.st = stackup(path)
        self.active = {li for li, l in enumerate(LAYERS) if self.b.IsLayerEnabled(l)}   # all six unless a four-layer board
        outline = pcb.SHAPE_POLY_SET()
        self.outline = shape(outline) if self.b.GetBoardPolygonOutlines(outline) else Polygon()
        self.items = [[] for _ in LAYERS]           # (net, geom, label, kind)
        self.barrels = []                           # plated holes: vias and PTH pads
        self.npth = []
        self.pads = {}                              # 'REF.PAD' -> [pad]
        self.holes = []                             # every drilled hole (copper removed)
        for fp in self.b.GetFootprints():
            ref = fp.GetReference()
            for p in fp.Pads():
                key = f'{ref}.{p.GetNumber()}'
                self.pads.setdefault(key, []).append(p)
                pos = p.GetPosition(); x, y = mm(pos.x), mm(pos.y)
                ds = p.GetDrillSize(); dx, dy = mm(ds.x), mm(ds.y)
                hole = None
                if dx > 0:
                    hole = slot(x, y, dx, dy, p.GetOrientation().AsDegrees()) if p.GetDrillShape() == 1 and abs(dx-dy) > 1e-6 else Point(x, y).buffer(dx/2, 32)
                    self.holes.append(hole)
                if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                    if hole is not None: self.npth.append(dict(label=key, geom=hole))
                    continue
                for li, l in enumerate(LAYERS):
                    if li in self.active and p.IsOnLayer(l) and p.FlashLayer(l):
                        self.items[li].append((p.GetNetname(), pad_shape(p, l), key, 'pad'))
                if hole is not None and p.GetAttribute() == pcb.PAD_ATTRIB_PTH:
                    lo, hi = min(dx, dy), max(dx, dy)
                    self.barrels.append(dict(kind='pth', label=key, net=p.GetNetname(), x=x, y=y,
                        d_mm=(math.pi*lo + 2*(hi-lo))/math.pi, drill_mm=lo, span=(0, 5), hole=hole,
                        ring={li: pad_shape(p, l) for li, l in enumerate(LAYERS) if li in self.active and p.IsOnLayer(l) and p.FlashLayer(l)}))
        for t in self.b.GetTracks():
            net = t.GetNetname()
            if t.Type() == pcb.PCB_VIA_T:
                pos = t.GetPosition(); x, y = mm(pos.x), mm(pos.y); d = mm(t.GetDrillValue())
                a, b2 = LAYERS.index(t.TopLayer()), LAYERS.index(t.BottomLayer())
                span = (min(a, b2), max(a, b2)); ring = {}
                for li in range(span[0], span[1] + 1):
                    if li in self.active and t.FlashLayer(LAYERS[li]):
                        poly = pcb.SHAPE_POLY_SET()
                        t.TransformShapeToPolygon(poly, LAYERS[li], 0, nm(.002), pcb.ERROR_OUTSIDE)
                        ring[li] = shape(poly)
                        self.items[li].append((net, ring[li], 'via@%.2f,%.2f' % (x, y), 'via'))
                hole = Point(x, y).buffer(d/2, 32); self.holes.append(hole)
                self.barrels.append(dict(kind='via', label='via@%.2f,%.2f' % (x, y), net=net, x=x, y=y,
                                         d_mm=d, drill_mm=d, span=span, hole=hole, ring=ring))
                continue
            for li, l in enumerate(LAYERS):
                if t.IsOnLayer(l):
                    poly = pcb.SHAPE_POLY_SET()
                    t.TransformShapeToPolygon(poly, l, 0, nm(.002), pcb.ERROR_OUTSIDE)
                    self.items[li].append((net, shape(poly), 'track', 'track'))
        for z in self.b.Zones():
            if z.GetIsRuleArea(): continue
            for li, l in enumerate(LAYERS):
                if z.IsOnLayer(l):
                    g = shape(z.GetFilledPolysList(l))
                    if not g.is_empty: self.items[li].append((z.GetNetname(), g, 'zone ' + (z.GetZoneName() or z.GetNetname()), 'zone'))
        if self.outline.is_empty:
            self.outline = unary_union([g for its in self.items for _, g, _, _ in its]).envelope
        for poly in getattr(self.outline, 'geoms', [self.outline]):
            for ring in poly.interiors: self.npth.append(dict(label='board cutout', geom=Polygon(ring)))
        self.h = cell_mm
        x0, y0, x1, y1 = self.outline.bounds
        self.x0, self.y0 = x0 - cell_mm, y0 - cell_mm
        self.nx = int(math.ceil((x1 - x0)/cell_mm)) + 2; self.ny = int(math.ceil((y1 - y0)/cell_mm)) + 2
        self.holes_u = unary_union(self.holes) if self.holes else Polygon()

    def pad_list(self, specs):
        out = []
        for s in specs:
            ref, _, num = s.rpartition('.')
            hit = [p for k, ps in self.pads.items() for p in ps
                   if fnmatch.fnmatchcase(k.rpartition('.')[0], ref) and fnmatch.fnmatchcase(k.rpartition('.')[2], num)]
            if not hit: raise ValueError(f'pad {s} not found on the board')
            out += [(f'{p.GetParentFootprint().GetReference()}.{p.GetNumber()}', p) for p in hit]
        return out

    def net_geoms(self, li, net=None, kinds=None):
        return [g for n, g, _, k in self.items[li] if (net is None or n == net) and (kinds is None or k in kinds)]

    # -- raster: exact pixel-centre sampling at PX_MM, block-averaged to cells (PIL fills inclusively,
    #    so every drawn ring is first shrunk by half a pixel)
    def raster(self, zones, others, h=None, holes=True, win=None):
        h = h or self.h
        nx, ny = (int(math.ceil(self.nx*self.h/h)), int(math.ceil(self.ny*self.h/h)))
        cov = np.zeros((ny, nx), np.float32)
        geoms = [g for g in zones + others if not g.is_empty]
        if not geoms: return cov
        bx0, by0, bx1, by1 = unary_union([g.envelope for g in geoms]).bounds
        ix0 = max(0, int((bx0 - self.x0)/h) - 1); iy0 = max(0, int((by0 - self.y0)/h) - 1)
        ix1 = min(nx, int((bx1 - self.x0)/h) + 2); iy1 = min(ny, int((by1 - self.y0)/h) + 2)
        s = max(2, int(round(h/PX_MM))); px = h/s
        im = Image.new('L', ((ix1-ix0)*s, (iy1-iy0)*s), 0); dr = ImageDraw.Draw(im)
        ox, oy = self.x0 + ix0*h, self.y0 + iy0*h
        def draw(ring_geom, val):
            g = ring_geom.buffer(-px/2, 4)
            for p in getattr(g, 'geoms', [g]):
                if p.is_empty or p.geom_type != 'Polygon': continue
                c = np.asarray(p.exterior.coords)
                pts = list(zip(((c[:, 0]-ox)/px).tolist(), ((c[:, 1]-oy)/px).tolist()))
                if len(pts) >= 3: dr.polygon(pts, fill=val)
        zu = unary_union(zones) if zones else Polygon()
        polys = sorted(getattr(zu, 'geoms', [zu]), key=lambda p: -p.area)
        for p in polys:
            if p.is_empty: continue
            draw(Polygon(p.exterior), 1)
            for r in p.interiors: draw(Polygon(r), 0)
        for g in others:
            for p in getattr(g, 'geoms', [g]):
                if p.is_empty: continue
                draw(Polygon(p.exterior), 1)
                for r in p.interiors: draw(Polygon(r), 0)
        if holes:
            box_ = box(ox, oy, ox + (ix1-ix0)*h, oy + (iy1-iy0)*h)
            for hgeom in self.holes:
                if hgeom.intersects(box_): draw(hgeom, 0)
        a = np.asarray(im, np.float32).reshape(iy1-iy0, s, ix1-ix0, s).mean((1, 3))
        cov[iy0:iy1, ix0:ix1] = a
        return cov

    def cell_of(self, x, y, h=None):
        h = h or self.h
        return int((y - self.y0)/h), int((x - self.x0)/h)

    def xy_of(self, iy, ix, h=None):
        h = h or self.h
        return float(self.x0 + (ix + .5)*h), float(self.y0 + (iy + .5)*h)


def slot(x, y, dx, dy, deg):
    r = min(dx, dy)/2; L = max(dx, dy) - 2*r
    g = LineString([(-L/2, 0), (L/2, 0)]).buffer(r, 16) if dx >= dy else LineString([(0, -L/2), (0, L/2)]).buffer(r, 16)
    from shapely import affinity
    return affinity.translate(affinity.rotate(g, -deg, origin=(0, 0)), x, y)


# ---------------------------------------------------------------- copper network
class Network:
    """Cells of one net on every layer, joined through via and plated-hole barrels, plus terminals.

    Link kinds: 0 in-plane x, 1 in-plane y, 2 barrel segment, 3 contact (terminal or barrel to ring cell).
    In-plane weight 'f' is the harmonic mean of the two cells' copper coverage (squares)."""

    def __init__(self, B, net, terminals, plating_mm):
        self.B, self.net, h = B, net, B.h
        self.cov = []
        for li in range(6):
            self.cov.append(B.raster(B.net_geoms(li, net, ('zone',)), B.net_geoms(li, net, ('pad', 'track', 'via'))))
        ny, nx = self.cov[0].shape
        act = np.array([c > .01 for c in self.cov])
        idx = -np.ones(act.shape, np.int64); n = int(act.sum()); idx[act] = np.arange(n)
        L, IY, IX = np.nonzero(act)
        nodes_l, nodes_iy, nodes_ix = list(L), list(IY), list(IX)
        X = list(B.x0 + (IX + .5)*h); Y = list(B.y0 + (IY + .5)*h); kind = [0]*n
        li_, lj_, lw_, lk_, ll_, lv_ = [], [], [], [], [], []
        for li in range(6):
            c = self.cov[li]
            for ax, k in ((1, 0), (0, 1)):
                a = act[li][:, :-1] & act[li][:, 1:] if ax == 1 else act[li][:-1, :] & act[li][1:, :]
                iy, ix = np.nonzero(a)
                jy, jx = (iy, ix + 1) if ax == 1 else (iy + 1, ix)
                f1, f2 = c[iy, ix], c[jy, jx]
                li_.append(idx[li, iy, ix]); lj_.append(idx[li, jy, jx]); lw_.append(2*f1*f2/(f1+f2))
                lk_.append(np.full(len(iy), k)); ll_.append(np.full(len(iy), li)); lv_.append(np.full(len(iy), -1))
        extra_i, extra_j, extra_w, extra_k, extra_l, extra_v = [], [], [], [], [], []
        def node(x, y, k, l=-1):
            nodes_l.append(l); nodes_iy.append(-1); nodes_ix.append(-1); X.append(x); Y.append(y); kind.append(k)
            return len(X) - 1
        def contact(nid, li, geom, x, y):
            iy0, ix0 = B.cell_of(x, y)
            g = geom.buffer(h*.25)
            gx0, gy0, gx1, gy1 = g.bounds
            ys = np.arange(max(0, int((gy0-B.y0)/h)), min(ny, int((gy1-B.y0)/h) + 1))
            xs = np.arange(max(0, int((gx0-B.x0)/h)), min(nx, int((gx1-B.x0)/h) + 1))
            got = 0
            if len(ys) and len(xs):
                gy, gx = np.meshgrid(ys, xs, indexing='ij'); gy, gx = gy.ravel(), gx.ravel()
                inside = shapely.contains_xy(g, B.x0 + (gx+.5)*h, B.y0 + (gy+.5)*h) & act[li, gy, gx]
                for a_, b_ in zip(gy[inside], gx[inside]):
                    extra_i.append(nid); extra_j.append(idx[li, a_, b_]); extra_w.append(CONTACT*self.cov[li][a_, b_])
                    extra_k.append(3); extra_l.append(li); extra_v.append(-1); got += 1
            if not got and 0 <= iy0 < ny and 0 <= ix0 < nx and act[li, iy0, ix0]:
                extra_i.append(nid); extra_j.append(idx[li, iy0, ix0]); extra_w.append(CONTACT*self.cov[li][iy0, ix0])
                extra_k.append(3); extra_l.append(li); extra_v.append(-1); got = 1
            return got
        # barrels
        self.vias = []
        zm = B.st['zmid']
        for vb in B.barrels:
            if vb['net'] != net: continue
            a0, a1 = vb['span']; ids = []
            span = [li for li in range(a0, a1 + 1) if li in B.active]
            for li in span:
                nid = node(vb['x'], vb['y'], 1, li); ids.append(nid)
                if li in vb['ring']: contact(nid, li, vb['ring'][li], vb['x'], vb['y'])
            area = math.pi*plating_mm*(vb['d_mm'] + plating_mm)          # mm2
            vi = len(self.vias)
            self.vias.append(dict(label=vb['label'], kind=vb['kind'], x=vb['x'], y=vb['y'], drill_mm=vb['drill_mm'],
                                  area_mm2=area, nodes=ids))
            for k in range(len(ids) - 1):
                lz = zm[span[k + 1]] - zm[span[k]]
                extra_i.append(ids[k]); extra_j.append(ids[k+1]); extra_w.append(area/lz)   # mm2/mm; times sigma later
                extra_k.append(2); extra_l.append(-1); extra_v.append(vi)
        # terminals
        self.term = {}
        self.term_cells = set()
        for name, pads in terminals.items():
            for key, p in pads:
                if p.GetNetname() != net: raise ValueError(f'{key} is on net {p.GetNetname()!r}, not {net!r}')
            pos = pads[0][1].GetPosition()
            nid = node(float(np.mean([mm(p.GetPosition().x) for _, p in pads])),
                       float(np.mean([mm(p.GetPosition().y) for _, p in pads])), 2)
            got = 0
            for key, p in pads:
                for li, l in enumerate(LAYERS):
                    if p.IsOnLayer(l) and p.FlashLayer(l):
                        before = len(extra_j)
                        got += contact(nid, li, pad_shape(p, l), mm(p.GetPosition().x), mm(p.GetPosition().y))
                        for j in extra_j[before:]: self.term_cells.add(j)
            if not got: raise ValueError(f'terminal {name}: no copper of {net} under the pads')
            self.term[name] = nid
        self.n = len(X)
        self.l = np.array(nodes_l); self.iy = np.array(nodes_iy); self.ix = np.array(nodes_ix)
        self.x = np.array(X); self.y = np.array(Y); self.kind = np.array(kind)
        self.li = np.concatenate(li_ + [np.array(extra_i, np.int64)]); self.lj = np.concatenate(lj_ + [np.array(extra_j, np.int64)])
        self.lw = np.concatenate(lw_ + [np.array(extra_w, float)]); self.lk = np.concatenate(lk_ + [np.array(extra_k, int)])
        self.ll = np.concatenate(ll_ + [np.array(extra_l, int)]); self.lv = np.concatenate(lv_ + [np.array(extra_v, int)])
        self.cells = int(act.sum())

    def weights(self, sheet, barrel):
        """sheet: per-layer conductance per square (scalar or (ny,nx) array); barrel: factor for barrel area/length."""
        w = np.empty(len(self.lw))
        inplane = self.lk <= 1
        for li in range(6):
            s = sheet[li]
            m = inplane & (self.ll == li)
            if np.isscalar(s): w[m] = self.lw[m]*s
            else:
                a, b = self.li[m], self.lj[m]
                w[m] = self.lw[m]*2/(1/s[self.iy[a], self.ix[a]] + 1/s[self.iy[b], self.ix[b]])
            m = (self.lk == 3) & (self.ll == li)
            j = self.lj[m]
            w[m] = self.lw[m]*(s if np.isscalar(s) else s[self.iy[j], self.ix[j]])
        m = self.lk == 2
        w[m] = self.lw[m]*barrel if np.isscalar(barrel) else barrel(self.lw[m], self.lv[m])
        return w

    def solve(self, w, rhs, ground):
        """Solve the Laplacian with fixed-zero potential at 'ground' nodes (one per connected part with injections)."""
        A = sp.coo_matrix((np.concatenate([w, w]), (np.concatenate([self.li, self.lj]), np.concatenate([self.lj, self.li]))),
                          shape=(self.n, self.n)).tocsr()
        ncomp, lab = connected_components(A, directed=False)
        rhs = np.atleast_2d(rhs.T).T if rhs.ndim == 1 else rhs
        fixed = {}
        for g in ground: fixed.setdefault(lab[g], g)
        ground = list(fixed.values())
        inj = np.nonzero(np.abs(rhs).sum(1) > 0)[0]
        for i in inj:
            if lab[i] not in fixed:
                raise RuntimeError(f'{self.net}: an injection point is not connected to the reference terminal through copper')
        keep = np.isin(lab, list(fixed))
        for g in ground: keep[g] = False
        deg = np.asarray(A.sum(1)).ravel()
        L = (sp.diags(deg) - A).tocsc()
        kidx = np.nonzero(keep)[0]
        Lk = L[kidx][:, kidx].tocsc()
        lu = sla.splu(Lk, permc_spec='MMD_AT_PLUS_A')
        V = np.full((self.n, rhs.shape[1]), np.nan); V[np.isin(lab, list(fixed))] = 0
        V[kidx] = lu.solve(np.ascontiguousarray(rhs[kidx]))
        return V


# ---------------------------------------------------------------- 1. DC
def dc_check(B, spec, rho, plating):
    out = []; losses = []
    sigma = 1/rho
    lim = {float(k): float(v) for k, v in spec.get('via_limits_a', {'0.3': 2.0, '0.4': 3.0}).items()}
    def via_limit(d):
        keys = sorted(lim)
        below = [k for k in keys if k <= d + 1e-6]
        return lim[below[-1]] if below else lim[keys[0]]*d/keys[0]
    for net_spec in spec.get('dc', []):
        net = net_spec['net']; t0 = time.time()
        terms = {}; inj = []
        for p in net_spec['paths']:
            src = B.pad_list(p['source']); snk = B.pad_list(p['sink'])
            # A terminal can source one path and sink another on the same net.
            def groups(pads, mode):
                if mode == 'equal': return [(k, [(k, q)]) for k, q in pads]
                if mode != 'shared': raise ValueError('split must be shared or equal')
                return [('+'.join(sorted({k for k, _ in pads})), pads)]
            gs = groups(src, p.get('source_split', 'shared'))
            gk = groups(snk, p.get('sink_split', 'shared'))
            for name, pads in gs + gk:
                for other, op in terms.items():
                    if other != name and {k for k, _ in pads} & {k for k, _ in op}:
                        raise ValueError(f'pad used in two different terminal groups: {name} / {other}')
                terms[name] = pads
            inj.append((p, [g[0] for g in gs], [g[0] for g in gk]))
        N = Network(B, net, terms, plating)
        t_m = B.st['t_mm']*1e-3
        w = N.weights([sigma*t for t in t_m], sigma*1e-3)            # barrel lw is mm2/mm -> m
        # rhs: column 0 = all paths together, then one column per path alone
        R = np.zeros((N.n, 1 + len(inj)))
        for k, (p, gs, gk) in enumerate(inj):
            I = float(p['amps'])
            for col in (0, k + 1):
                for g in gs: R[N.term[g], col] += I/len(gs)
                for g in gk: R[N.term[g], col] -= I/len(gk)
        ground = [N.term[inj[0][2][0]]]
        A_ = sp.coo_matrix((w, (N.li, N.lj)), shape=(N.n, N.n))
        lab = connected_components(A_, directed=False)[1]
        errors = []
        for k, (p, gs, gk) in enumerate(inj):
            comps = {lab[N.term[g]] for g in gs + gk}
            if len(comps) > 1:
                errors.append(f"path {p.get('name', k+1)}: source and sink are not connected through copper of {net}")
                R[:, k + 1] = 0
        R[:, 0] = R[:, 1:].sum(1)
        ground = [N.term[g] for (p, gs, gk) in inj for g in gs[:1]]
        V = N.solve(w, R, ground)
        dV = np.nan_to_num(V[N.li] - V[N.lj])
        I = w[:, None]*dV
        nonc = N.lk != 3
        loss_link = (w*dV[:, 0]**2)
        loss = float(loss_link[nonc].sum())
        # cell-level loss (both ends), for the thermal model
        q = np.zeros((6,) + N.cov[0].shape)
        for end in (N.li, N.lj):
            e = end[nonc]; lw = loss_link[nonc]/2
            cellm = N.kind[e] == 0
            np.add.at(q, (N.l[e[cellm]], N.iy[e[cellm]], N.ix[e[cellm]]), lw[cellm])
            bm = N.kind[e] != 0
            for node_, val in zip(e[bm], lw[bm]):
                iy, ix = B.cell_of(N.x[node_], N.y[node_])
                q[0, min(max(iy, 0), q.shape[1]-1), min(max(ix, 0), q.shape[2]-1)] += val
        losses.append(q.sum(0))
        # current density (cell field, A/mm2)
        h_m = B.h*1e-3
        layers = []
        for li in range(6):
            Ex = np.zeros(N.cov[0].shape); Ey = np.zeros(N.cov[0].shape); cx = np.zeros_like(Ex); cy = np.zeros_like(Ey)
            for k, (E, C) in ((0, (Ex, cx)), (1, (Ey, cy))):
                m = (N.lk == k) & (N.ll == li)
                e = np.abs(dV[m, 0])/h_m
                for end in (N.li[m], N.lj[m]):
                    np.add.at(E, (N.iy[end], N.ix[end]), e); np.add.at(C, (N.iy[end], N.ix[end]), 1)
            J = sigma*np.sqrt((Ex/np.maximum(cx, 1))**2 + (Ey/np.maximum(cy, 1))**2)/1e6
            tm = np.zeros_like(J, bool)
            tc = np.array(sorted(N.term_cells), np.int64)
            if len(tc):
                tc = tc[N.l[tc] == li]; tm[N.iy[tc], N.ix[tc]] = True
            J[tm] = 0
            if J.max() > 0:
                iy, ix = np.unravel_index(np.argmax(J), J.shape); x, y = B.xy_of(iy, ix)
                inl = (N.ll == li) & (N.lk <= 1)
                layers.append(dict(layer=LAYER_NAMES[li], peak_a_mm2=round(float(J.max()), 2), at_mm=[round(x, 2), round(y, 2)],
                                   p99_a_mm2=round(float(np.percentile(J[J > 0], 99)), 2),
                                   copper_cells=int((N.cov[li] > .01).sum()), loss_w=round(float(loss_link[inl].sum()), 4)))
        # vias
        vias = []
        for vi, v in enumerate(N.vias):
            m = (N.lk == 2) & (N.lv == vi)
            amps = float(np.abs(I[m, 0]).max()) if m.any() else 0.0
            vias.append(dict(label=v['label'], kind=v['kind'], drill_mm=v['drill_mm'], amps=amps,
                             limit_a=via_limit(v['drill_mm']), j_a_mm2=amps/v['area_mm2']))
        carrying = sorted([v for v in vias if v['amps'] > 1e-3], key=lambda v: -v['amps'])
        amps_arr = np.array([v['amps'] for v in carrying]) if carrying else np.zeros(1)
        flagged = [dict(label=v['label'], amps=round(v['amps'], 3), limit_a=v['limit_a']) for v in carrying
                   if v['kind'] == 'via' and v['amps'] > v['limit_a']]
        # paths
        paths = []
        rfac = 1 + ALPHA*(spec['_temp'] - 20)
        for k, (p, gs, gk) in enumerate(inj):
            Ia = float(p['amps'])
            if not R[:, k+1].any():
                paths.append(dict(name=p.get('name', f'path{k+1}'), amps=Ia, error='open circuit: source and sink not joined by copper'))
                continue
            vs = np.mean([V[N.term[g], k+1] for g in gs]); vk = [V[N.term[g], k+1] for g in gk]
            vs0 = np.mean([V[N.term[g], 0] for g in gs]); vk0 = [V[N.term[g], 0] for g in gk]
            Rp = (vs - np.mean(vk))/Ia
            cut = narrowest(N, V[:, k+1], I[:, k+1], w, vs, max(vk), B, sigma)
            cut.update(ipc_equivalent(cut, Ia, B.st))
            paths.append(dict(name=p.get('name', f'path{k+1}'), amps=Ia, resistance_mohm=round(Rp*1e3, 4),
                              resistance_20c_mohm=round(Rp/rfac*1e3, 4),
                              drop_alone_mv=round((vs - min(vk))*1e3, 3), drop_combined_mv=round((vs0 - min(vk0))*1e3, 3),
                              loss_alone_w=round(float((w*dV[:, k+1]**2)[nonc].sum()), 4),
                              sink_terminal_mv=[round((vs0 - x)*1e3, 3) for x in vk0], narrowest=cut))
        out.append(dict(net=net, errors=errors, cell_mm=B.h, copper_cells=N.cells, nodes=N.n, total_loss_w=round(loss, 4), layers=layers,
                        vias=dict(count=len(N.vias), carrying=len(carrying), max_a=round(float(amps_arr.max()), 3),
                                  mean_a=round(float(amps_arr.mean()), 3), p90_a=round(float(np.percentile(amps_arr, 90)), 3),
                                  top=[dict(label=v['label'], amps=round(v['amps'], 3), drill_mm=v['drill_mm'], limit_a=v['limit_a']) for v in carrying[:10]],
                                  histogram_a=np.histogram(amps_arr, bins=[0, .25, .5, 1, 1.5, 2, 3, 5, 1e9])[0].tolist(),
                                  histogram_edges_a=[0, .25, .5, 1, 1.5, 2, 3, 5, 'inf'],
                                  over_limit=flagged), paths=paths, seconds=round(time.time()-t0, 1)))
    return out, (sum(losses) if losses else None)


def narrowest(N, V, I, w, vhi, vlo, B, sigma):
    """Smallest copper cross-section crossed by an isopotential cut between the path terminals."""
    m = N.lk != 3
    a = np.zeros(len(N.lk)); bm = N.lk == 2
    a[bm] = np.array([N.vias[v]['area_mm2'] for v in N.lv[bm]])*1e-6       # barrel area m2
    t = B.st['t_mm']*1e-3
    inpl = N.lk <= 1
    a[inpl] = N.lw[inpl]*B.h*1e-3*t[N.ll[inpl]]
    vi, vj = V[N.li], V[N.lj]
    lo, hi = np.minimum(vi, vj), np.maximum(vi, vj)
    ok = m & np.isfinite(lo)
    span = vhi - vlo
    if not span > 0: return dict(area_mm2=None)
    levels = vlo + span*np.linspace(.02, .98, 241)
    s = np.searchsorted(levels, lo[ok], 'left'); e = np.searchsorted(levels, hi[ok], 'left')
    diff = np.zeros(len(levels) + 1); np.add.at(diff, s, a[ok]); np.add.at(diff, e, -a[ok])
    area = np.cumsum(diff)[:-1]
    k = int(np.argmin(area)); lv = levels[k]
    cross = ok & (lo < lv) & (hi >= lv)
    ci = np.nonzero(cross)[0]
    wgt = np.abs(I[ci]); wgt = wgt/wgt.sum() if wgt.sum() > 0 else np.ones(len(ci))/len(ci)
    xm = (N.x[N.li[ci]] + N.x[N.lj[ci]])/2; ym = (N.y[N.li[ci]] + N.y[N.lj[ci]])/2
    per = {}
    for li in range(6):
        sel = ci[N.ll[ci] == li]
        if len(sel): per[LAYER_NAMES[li]] = dict(area_mm2=round(float(a[sel].sum()*1e6), 4), amps=round(float(np.abs(I[sel]).sum()), 3),
                                                  width_mm=round(float(a[sel].sum()*1e6/B.st['t_mm'][li]), 3))
    sel = ci[N.lk[ci] == 2]
    if len(sel): per['barrels'] = dict(area_mm2=round(float(a[sel].sum()*1e6), 4), amps=round(float(np.abs(I[sel]).sum()), 3), count=int(len(sel)))
    return dict(area_mm2=round(float(area[k]*1e6), 4), at_mm=[round(float((xm*wgt).sum()), 2), round(float((ym*wgt).sum()), 2)],
                level_fraction=round(float((lv - vlo)/span), 3), by_layer=per,
                method='minimum over 241 isopotential levels (2-98 % of the terminal span) of the copper cross-section crossing the level')


def ipc2221_rise(I, area_mil2, inner):
    k = .024 if inner else .048
    return (I/(k*area_mil2**.725))**(1/.44) if area_mil2 > 0 else float('inf')


def ipc2152_rise(I, area_mil2):
    # Curve fit of the IPC-2152 basic chart used by common calculators (no board/plane modifiers):
    # A[mil2] = (117.555 dT^-0.913 + 1.15) * I^(0.84 dT^-0.108 + 1.159); solved for dT by bisection.
    f = lambda dT: (117.555*dT**-.913 + 1.15)*I**(.84*dT**-.108 + 1.159) - area_mil2
    lo, hi = 1e-3, 1e4
    if f(hi) > 0: return float('inf')
    if f(lo) < 0: return 0.0
    for _ in range(100):
        mid = math.sqrt(lo*hi)
        if f(mid) > 0: lo = mid
        else: hi = mid
    return hi


def ipc_equivalent(cut, I, st):
    if not cut.get('area_mm2'): return {}
    if not any(k != 'barrels' for k in cut['by_layer']):
        b = cut['by_layer']['barrels']
        return dict(ipc2221_rise_c=None, ipc2152_fit_rise_c=None, barrel_j_a_mm2=round(I/b['area_mm2'], 2),
                    ipc_note='narrowest cut is via/hole barrels only; see via currents')
    mil2 = 1/0.0254**2
    res = {}
    worst = 0; worst2 = 0
    for name, d in cut['by_layer'].items():
        if name == 'barrels': continue
        li = LAYER_NAMES.index(name); share = d['amps']
        if share <= 0: continue
        r1 = ipc2221_rise(share, d['area_mm2']*mil2, li not in (0, 5)); r2 = ipc2152_rise(share, d['area_mm2']*mil2)
        d['ipc2221_rise_c'] = round(r1, 2); d['ipc2152_fit_rise_c'] = round(r2, 2)
        worst = max(worst, r1); worst2 = max(worst2, r2)
    return dict(ipc2221_rise_c=round(worst, 2), ipc2152_fit_rise_c=round(worst2, 2),
                ipc_note='per-layer share of the cut current and copper area treated as one isolated conductor; '
                         'equivalent-width screening only, the grid thermal model is the board estimate')


# ---------------------------------------------------------------- 2. thermal
THERMAL_LIMITS = ('Steady state, one temperature per cell through the board thickness (copper and FR4 lumped); '
                  'lateral conductance = k_FR4 x dielectric thickness + k_Cu x copper thickness x local coverage of all copper per layer; '
                  'convection h on both faces, no radiation, no airflow, no enclosure; parts are heat sources only (their bodies do not spread or sink heat); '
                  'copper loss taken from the DC solve at the stated resistivity temperature (not iterated); still-air h=10 W/m2K is conservative for small rises.')


def thermal_check(B, spec, q_dc, part_heat):
    th = spec.get('thermal', {})
    H = float(th.get('cell_mm', .5)); m = max(1, int(round(H/B.h))); H = m*B.h
    hconv = float(th.get('h_w_m2k', 10)); kfr = float(th.get('k_fr4', .3))
    ny, nx = int(math.ceil(B.ny/m)), int(math.ceil(B.nx/m))
    domc = B.raster([B.outline], [], h=H, holes=False)[:ny, :nx]; dom = domc > .01
    t_d = (B.st['thickness_mm'] - B.st['t_mm'].sum())*1e-3
    s = np.full((ny, nx), kfr*t_d)
    for li in range(6):
        cov = B.raster(B.net_geoms(li, None, ('zone',)), B.net_geoms(li, None, ('pad', 'track', 'via')), h=H)[:ny, :nx]
        s += K_CU*B.st['t_mm'][li]*1e-3*cov
    Q = np.zeros((ny, nx))
    if q_dc is not None:
        qq = np.zeros((ny*m, nx*m)); qq[:q_dc.shape[0], :q_dc.shape[1]] = q_dc[:ny*m, :nx*m]
        Q += qq.reshape(ny, m, nx, m).sum((1, 3))
    Qcu = Q.copy()   # copper loss alone: the copper's own heating, apart from the parts' heat
    sources = []
    explicit = {x['ref'] for x in th.get('sources', []) if 'ref' in x}
    for src in list(th.get('sources', [])) + [x for x in part_heat if x['ref'] not in explicit]:
        W = float(src['w'])
        if 'rect_mm' in src: g = box(*src['rect_mm'])
        else:
            fp = B.b.FindFootprintByReference(src['ref'])
            if fp is None: raise ValueError(f"heat source {src['ref']} not on the board")
            g = unary_union([pad_shape(p, pcb.B_Cu if fp.IsFlipped() else pcb.F_Cu) for p in fp.Pads()]) or None
            if g is None or g.is_empty:
                bb = fp.GetBoundingBox(); g = box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        cov = B.raster([], [g], h=H, holes=False)[:ny, :nx]*dom
        if cov.sum() <= 0: raise ValueError(f'heat source {src} lies outside the board')
        Q += W*cov/cov.sum(); sources.append(dict(src, w=W))
    gconv = np.where(dom, 2*hconv*(H*1e-3)**2*domc, 0.0)
    for hs in th.get('heatsinks', []):
        cov = B.raster([box(*hs['rect_mm'])], [], h=H, holes=False)[:ny, :nx]*dom
        gconv = gconv + (1/float(hs['k_per_w']))*cov/cov.sum()
    idx = -np.ones((ny, nx), np.int64); n = int(dom.sum()); idx[dom] = np.arange(n)
    I_, J_, W_ = [], [], []
    for a, b in (((slice(None), slice(None, -1)), (slice(None), slice(1, None))), ((slice(None, -1), slice(None)), (slice(1, None), slice(None)))):
        ok = dom[a] & dom[b]
        sa, sb = s[a][ok], s[b][ok]
        I_.append(idx[a][ok]); J_.append(idx[b][ok]); W_.append(2*sa*sb/(sa + sb))
    I_ = np.concatenate(I_); J_ = np.concatenate(J_); W_ = np.concatenate(W_)
    A = sp.coo_matrix((np.concatenate([-W_, -W_]), (np.concatenate([I_, J_]), np.concatenate([J_, I_]))), shape=(n, n)).tocsr()
    A = A + sp.diags(-np.asarray(A.sum(1)).ravel() + gconv[dom])
    T = np.full((ny, nx), np.nan); Tcu = T.copy()
    sol = sla.spsolve(A.tocsc(), np.column_stack([Q[dom], Qcu[dom]])); T[dom] = sol[:, 0]; Tcu[dom] = sol[:, 1]
    iy, ix = np.unravel_index(np.nanargmax(T), T.shape); x, y = B.xy_of(iy, ix, H)
    cy_, cx_ = np.unravel_index(np.nanargmax(Tcu), Tcu.shape); xc, yc = B.xy_of(cy_, cx_, H)
    return dict(cell_mm=H, h_w_m2k=hconv, k_fr4=kfr, k_cu=K_CU, total_heat_w=round(float(Q.sum()), 4),
                copper_loss_w=round(float(q_dc.sum()), 4) if q_dc is not None else 0.0, sources=sources,
                heatsinks=th.get('heatsinks', []), peak_rise_c=round(float(np.nanmax(T)), 2), at_mm=[round(x, 2), round(y, 2)],
                mean_rise_c=round(float(np.nanmean(T)), 3), copper_peak_rise_c=round(float(np.nanmax(Tcu)), 2),
                copper_at_mm=[round(xc, 2), round(yc, 2)], limits=THERMAL_LIMITS), T


def save_map(T, path):
    v = np.nan_to_num(T, nan=0.0); top = max(float(v.max()), 1e-9); u = np.clip(v/top, 0, 1)
    rgb = np.stack([np.clip(1.5 - np.abs(4*u - 3), 0, 1), np.clip(1.5 - np.abs(4*u - 2), 0, 1), np.clip(1.5 - np.abs(4*u - 1), 0, 1)], -1)
    rgb[np.isnan(T)] = 1
    Image.fromarray((rgb*255).astype(np.uint8)).resize((T.shape[1]*3, T.shape[0]*3), Image.NEAREST).save(path)


# ---------------------------------------------------------------- 3. series
def series_check(spec, dc):
    paths = {p['name']: (p, d['net']) for d in dc for p in d['paths']}
    out = []; heat = []
    for s in spec.get('series', []):
        Ia = float(s['amps']); total = 0.0; loss = 0.0; rows_ = []
        for el in s['chain']:
            if 'path' in el:
                p, net = paths[el['path']]
                if 'error' in p:
                    rows_.append(dict(path=el['path'], net=net, error=p['error'])); total = float('nan'); continue
                I = float(el.get('amps', p['amps']))
                if 'amps' in el: v = p['resistance_mohm']*1e-3*I
                else: v = p['drop_combined_mv']*1e-3
                rows_.append(dict(path=el['path'], net=net, amps=I, drop_mv=round(v*1e3, 3)))
            else:
                I = float(el.get('amps', Ia)); v = I*float(el['ohm'])
                rows_.append(dict(ref=el.get('ref', ''), ohm=float(el['ohm']), amps=I, drop_mv=round(v*1e3, 3), loss_w=round(I*v, 4)))
                loss += I*v
                if el.get('ref') and el.get('heat', True): heat.append(dict(ref=el['ref'], w=I*v, origin=f"series {s.get('name','')}"))
            total += v
        r = dict(name=s.get('name', ''), amps=Ia, drop_mv=round(total*1e3, 3), part_loss_w=round(loss, 4), chain=rows_)
        if 'volts' in s: r['drop_percent'] = round(100*total/float(s['volts']), 3)
        if 'max_drop_mv' in s: r['pass'] = total*1e3 <= float(s['max_drop_mv'])
        out.append(r)
    return out, heat


# ---------------------------------------------------------------- 4. isolation
def barrel_geoms(B, li, nets):
    return [(v['net'], v['hole'].buffer(.018), v['label'] + ' barrel') for v in B.barrels
            if v['span'][0] <= li <= v['span'][1] and v['net'] in nets]


def isolation_check(B, spec, cfg):
    rules = spec.get('isolation')
    if rules is None:
        rules = [dict(name=f'contract gap {i+1}', a=r['domains'][0], b=r['domains'][1], rect_mm=r.get('rect_mm'),
                      min_mm=r.get('min_mm', 2.5)) for i, r in enumerate(cfg.get('isolation', [])) if len(r.get('domains', [])) == 2]
    allnets = {n for its in B.items for n, *_ in its} | {v['net'] for v in B.barrels}
    out = []
    for r in rules:
        na = {n for n in allnets if n and any(fnmatch.fnmatchcase(n, p) for p in r['a'])}
        nb = {n for n in allnets if n and any(fnmatch.fnmatchcase(n, p) for p in r['b'])}
        req = float(r.get('min_mm', 2.5)); req_t = float(r.get('min_through_mm', req))
        per = []; A = []; Bg = []
        for li in range(6):
            ia = [(n, g, lab) for n, g, lab, _ in B.items[li] if n in na] + barrel_geoms(B, li, na)
            ib = [(n, g, lab) for n, g, lab, _ in B.items[li] if n in nb] + barrel_geoms(B, li, nb)
            A.append((unary_union([g for _, g, _ in ia]) if ia else Polygon(), ia))
            Bg.append((unary_union([g for _, g, _ in ib]) if ib else Polygon(), ib))
        best = None
        zm = B.st['zmid']; tt = B.st['t_mm']
        for la in range(6):
            for lb in range(6):
                ga, ia = A[la]; gb, ib = Bg[lb]
                if ga.is_empty or gb.is_empty: continue
                d = ga.distance(gb)
                dz = 0.0 if la == lb else abs(zm[la] - zm[lb]) - (tt[la] + tt[lb])/2
                d3 = math.hypot(d, dz)
                pa, pb = shapely.ops.nearest_points(ga, gb)
                lab_a = min(ia, key=lambda x: x[1].distance(pa))
                lab_b = min(ib, key=lambda x: x[1].distance(pb))
                row = dict(layer_a=LAYER_NAMES[la], layer_b=LAYER_NAMES[lb], lateral_mm=round(d, 4), distance_mm=round(d3, 4),
                           at_a=[round(pa.x, 3), round(pa.y, 3)], at_b=[round(pb.x, 3), round(pb.y, 3)],
                           item_a=f'{lab_a[0]} {lab_a[2]}', item_b=f'{lab_b[0]} {lab_b[2]}',
                           required_mm=req if la == lb else req_t)
                row['pass'] = d3 >= row['required_mm'] - 1e-6
                if la == lb or not row['pass'] or d3 < req: per.append(row)
                if best is None or d3 < best['distance_mm']: best = row
        npth = []
        gap = box(*r['rect_mm']) if r.get('rect_mm') else None
        seg = LineString([best['at_a'], best['at_b']]) if best else None
        for hgeom in B.npth:
            if (gap is not None and hgeom['geom'].intersects(gap)) or (seg is not None and seg.length > 0 and hgeom['geom'].intersects(seg)):
                c = hgeom['geom'].centroid
                npth.append(dict(label=hgeom['label'], at_mm=[round(c.x, 2), round(c.y, 2)],
                                 crosses_shortest_path=bool(seg is not None and seg.length > 0 and hgeom['geom'].intersects(seg))))
        in_gap = []
        if gap is not None:
            for li in range(6):
                for n, g, lab, _ in B.items[li]:
                    if not g.is_empty and g.intersection(gap.buffer(-1e-5)).area > 1e-7:
                        in_gap.append(f'{LAYER_NAMES[li]} {n} {lab}')
        out.append(dict(name=r.get('name', ''), a=r['a'], b=r['b'], nets_a=len(na), nets_b=len(nb), required_mm=req,
                        required_through_mm=req_t, minimum=best, layers=per, unplated_holes=npth, copper_in_gap=in_gap[:50],
                        **{'pass': bool(best and all(x['pass'] for x in per)) and not in_gap},
                        method='shapely exact distance between unions of filled zones, tracks, pads, via rings and plated barrels (hole + 18 um); '
                               'across layers: hypot(lateral, dielectric between copper faces). Straight-line distance: surface creepage around slots is not computed.'))
    return out


# ---------------------------------------------------------------- 5. loops
def loop_check(B, spec, plating):
    out = []
    cache = {}
    for lp in spec.get('loops', []):
        pads = [B.pad_list([s])[0] for s in lp['pads']]
        poly = []; notes = []
        for i, (ka, pa) in enumerate(pads):
            kb, pb = pads[(i + 1) % len(pads)]
            xa, ya = mm(pa.GetPosition().x), mm(pa.GetPosition().y); xb, yb = mm(pb.GetPosition().x), mm(pb.GetPosition().y)
            poly.append((xa, ya))
            if ka.split('.')[0] == kb.split('.')[0]: continue            # through the part body
            if pa.GetNetname() != pb.GetNetname() or not pa.GetNetname():
                notes.append(f'{ka}->{kb}: different nets, straight segment'); continue
            net = pa.GetNetname()
            N = Network(B, net, {'a': [(ka, pa)], 'b': [(kb, pb)]}, plating)
            wl = np.where(N.lk <= 1, B.h, np.where(N.lk == 2, N.lw*0 + .2, .001))
            if (N.lk == 2).any():
                zm = B.st['zmid']; m = N.lk == 2
                wl[m] = np.abs(zm[N.l[N.li[m]]] - zm[N.l[N.lj[m]]])
            G = sp.coo_matrix((wl, (N.li, N.lj)), shape=(N.n, N.n)).tocsr()
            dist, pred = dijkstra(G, directed=False, indices=N.term['a'], return_predecessors=True)
            t = N.term['b']
            if not np.isfinite(dist[t]):
                notes.append(f'{ka}->{kb}: no copper path on {net}; straight segment'); continue
            path = []
            while t != N.term['a'] and t >= 0:
                path.append(t); t = pred[t]
            path = path[::-1][:-1]
            poly += [(float(N.x[p]), float(N.y[p])) for p in path if N.kind[p] == 0 or N.kind[p] == 1]
            layers = sorted({LAYER_NAMES[N.l[p]] for p in path if N.kind[p] == 0})
            notes.append(f'{ka}->{kb}: {net} copper path {dist[N.term["b"]]:.2f} mm on {",".join(layers)}')
        c = np.array(poly)
        area = 0.5*abs(np.dot(c[:, 0], np.roll(c[:, 1], -1)) - np.dot(c[:, 1], np.roll(c[:, 0], -1)))
        per = float(np.sum(np.hypot(*(np.roll(c, -1, 0) - c).T)))
        w = float(lp.get('width_mm', 1.0)); a_eq = .2235*(w + B.st['t_mm'][0])*1e-3
        R = math.sqrt(area/math.pi)*1e-3
        Lh = MU0*R*(math.log(8*R/a_eq) - 2) if R > a_eq else 0.0
        r = dict(name=lp.get('name', ''), pads=lp['pads'], area_mm2=round(area, 3), perimeter_mm=round(per, 2),
                 inductance_nh=round(Lh*1e9, 3), segments=notes,
                 method='projected polygon through pad centres; between parts the shortest copper path of the shared net '
                        '(grid Dijkstra over all layers and vias, Manhattan steps); within a part a straight line. '
                        'L = mu0 R (ln(8R/a) - 2) for a circle of equal area, a = 0.2235 (w + t); no plane image currents (upper estimate).')
        if 'max_nh' in lp: r['pass'] = r['inductance_nh'] <= float(lp['max_nh'])
        if 'max_mm2' in lp: r['pass'] = r.get('pass', True) and area <= float(lp['max_mm2'])
        out.append(r)
    return out


# ---------------------------------------------------------------- 6. supply impedance
ESL_PKG = [('0201', .3e-9), ('0402', .4e-9), ('0603', .6e-9), ('0805', .8e-9), ('1206', 1.0e-9), ('1210', 1.0e-9), ('1812', 1.2e-9)]


def parse_value(s):
    m = re.match(r'\s*([0-9]*\.?[0-9]+)\s*([pnuµmk]?)', s.replace('μ', 'u'))
    if not m: return None
    return float(m.group(1))*{'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'µ': 1e-6, 'm': 1e-3, 'k': 1e3, '': 1}[m.group(2)]


def rail_check(B, spec, plating):
    out = []
    zm = B.st['zmid']
    for r in spec.get('rails', []):
        net, ref = r['net'], r.get('ref_net', 'GND')
        caps = {}
        if r.get('auto_caps', True):
            for fp in B.b.GetFootprints():
                ns = [p.GetNetname() for p in fp.Pads()]
                if fp.GetReference().startswith('C') and net in ns and ref in ns: caps[fp.GetReference()] = {}
        for c in r.get('caps', []):
            c = {'ref': c} if isinstance(c, str) else c; caps[c['ref']] = c
        load = B.pad_list(r['load'] if isinstance(r['load'], list) else [r['load']])
        terms = {'load': load}; capinfo = []
        for cref, c in caps.items():
            fp = B.b.FindFootprintByReference(cref)
            if fp is None: raise ValueError(f'capacitor {cref} not found')
            pp = [(f'{cref}.{p.GetNumber()}', p) for p in fp.Pads() if p.GetNetname() == net]
            if not pp: raise ValueError(f'{cref} has no pad on {net}')
            terms[cref] = pp
            C = c.get('c_f') or parse_value(fp.GetValue())
            if not C: raise ValueError(f'{cref}: capacitance not given and value {fp.GetValue()!r} not parsed')
            fpn = str(fp.GetFPID().GetLibItemName())
            esl = c.get('esl_h') or next((v for k, v in ESL_PKG if k in fpn), 1.5e-9)
            capinfo.append(dict(ref=cref, c_f=float(C), esr_ohm=float(c.get('esr_ohm', .01)), esl_h=float(esl), footprint=fpn))
        if not capinfo: raise ValueError(f'rail {r.get("name")}: no capacitors')
        N = Network(B, net, terms, plating)
        # sheet inductance mu0*d per square, d = distance to the nearest layer with reference-net zone copper at that cell
        refcov = [B.raster(B.net_geoms(li, ref, ('zone',)), []) > .5 for li in range(6)]
        sheet = []
        nref = 0
        for li in range(6):
            d = np.full(refcov[0].shape, B.st['thickness_mm'])
            for lm in range(6):
                if lm != li: d = np.where(refcov[lm], np.minimum(d, abs(zm[li] - zm[lm])), d)
            nref += int((d < B.st['thickness_mm']).sum())
            sheet.append(1/(MU0*d*1e-3))
        def barrel(lw, lv):
            res = np.empty(len(lw))
            for k, vi in enumerate(lv):
                v = N.vias[vi]; lz = v['area_mm2']/lw[k]*1e-3
                res[k] = 1/(MU0/(2*math.pi)*lz*math.log(1.0/(v['drill_mm']/2 + plating)))   # 1 mm return-via distance
            return res
        w = N.weights(sheet, barrel)
        cols = [c['ref'] for c in capinfo]
        R = np.zeros((N.n, len(cols)))
        for k, c in enumerate(cols): R[N.term[c], k] = 1
        V = N.solve(w, R, [N.term['load']])
        Lsp = np.array([V[N.term[c], k] for k, c in enumerate(cols)])
        f = np.logspace(math.log10(float(r.get('f_min_hz', 1e3))), math.log10(float(r.get('f_max_hz', 1e8))), 2000)
        wv = 2j*math.pi*f
        Y = np.zeros_like(wv)
        for c, L in zip(capinfo, Lsp):
            c['spreading_nh'] = round(float(L)*1e9, 4)
            Y += 1/(c['esr_ohm'] + wv*(c['esl_h'] + L) + 1/(wv*c['c_f']))
        if 'source' in r: Y += 1/(float(r['source'].get('r_ohm', 0)) + wv*float(r['source'].get('l_h', 0)) + 1e-12)
        Z = np.abs(1/Y); tgt = float(r.get('target_ohm', 0) or 0)
        k = int(np.argmax(Z/tgt if tgt else Z)); k2 = int(np.argmin(Z))
        res = dict(name=r.get('name', net), net=net, ref_net=ref, target_ohm=tgt or None, worst_hz=float(f[k]), worst_ohm=round(float(Z[k]), 5),
                   min_hz=float(f[k2]), min_ohm=round(float(Z[k2]), 5),
                   capacitors=capinfo, curve=[[float(f[i]), round(float(Z[i]), 5)] for i in range(0, 2000, 50)],
                   method='parallel branches ESR + jw(ESL + L_spread) + 1/(jwC); L_spread from a grid solve of the rail copper with sheet '
                          'inductance mu0*d (d = gap to nearest reference-net zone layer) and barrel inductance with a 1 mm return; '
                          'no mutual coupling between capacitor paths, no DC-bias derating, no plane resonance.')
        if tgt: res['pass'] = bool(Z.max() <= tgt)
        if nref == 0: res['warning'] = f'no {ref} zone found; d defaulted to board thickness'
        out.append(res)
    return out


# ---------------------------------------------------------------- 7. differential pairs
def pair_check(B, spec, cfg_pairs):
    pairs = spec.get('pairs')
    if pairs is None: pairs = cfg_pairs
    st = B.st; out = []
    for pr in pairs:
        nets = pr['nets']; refpat = pr.get('ref_nets', ['*GND*'])
        segs = {n: [] for n in nets}; vias = {n: 0 for n in nets}
        for t in B.b.GetTracks():
            n = t.GetNetname()
            if n not in segs: continue
            if t.Type() == pcb.PCB_VIA_T: vias[n] += 1; continue
            li = LAYERS.index(t.GetLayer())
            a, b = t.GetStart(), t.GetEnd()
            pts = [(mm(a.x), mm(a.y))]
            if t.Type() == pcb.PCB_ARC_T:
                c = t.GetMid(); pts.append((mm(c.x), mm(c.y)))
            pts.append((mm(b.x), mm(b.y)))
            segs[n].append((li, LineString(pts), mm(t.GetWidth())))
        if not all(segs.values()):
            out.append(dict(name=pr.get('name', '/'.join(nets)), nets=nets, error='a net has no routed tracks')); continue
        refz = [unary_union([g for n, g, _, k in B.items[li] if k == 'zone' and any(fnmatch.fnmatchcase(n, p) for p in refpat)] or [Polygon()]) for li in range(6)]
        thr = float(pr.get('coupled_max_gap_mm', pr.get('gap_mm', .3) + pr.get('tolerance_mm', .1) + .2))
        layers = {}; side = {}
        for k, n in enumerate(nets):
            o = nets[1 - k]
            side[n] = dict(length_mm=round(sum(s.length for _, s, _ in segs[n]), 3), vias=vias[n], uncoupled_mm=0.0, unreferenced_mm=0.0)
            for li, s, w in segs[n]:
                other = [(g, ww) for l2, g, ww in segs[o] if l2 == li]
                ds = np.arange(.05, s.length, .1) if s.length > .1 else np.array([s.length/2])
                step = s.length/len(ds)
                P = shapely.points([s.interpolate(d).coords[0] for d in ds])
                L = layers.setdefault(LAYER_NAMES[li], dict(widths=set(), gaps=[], length_mm={nets[0]: 0, nets[1]: 0}, unreferenced_mm={nets[0]: 0, nets[1]: 0}))
                L['widths'].add(round(w, 4)); L['length_mm'][n] += s.length
                if other:
                    gaps = np.min([shapely.distance(P, g) - (w + ww)/2 for g, ww in other], 0)
                    cpl = gaps <= thr
                    if k == 0: L['gaps'] += gaps[cpl].tolist()
                    side[n]['uncoupled_mm'] += float((~cpl).sum()*step)
                else: side[n]['uncoupled_mm'] += s.length
                adj = [li - 1, li + 1] if 0 < li < 5 else [1] if li == 0 else [4]
                h = min(st['gap_mm'][min(li, a)] for a in adj)
                okref = np.zeros(len(ds), bool)
                for a in adj:
                    if refz[a].is_empty: continue
                    er = refz[a].buffer(-(w/2 + h))
                    if not er.is_empty: okref |= shapely.contains_xy(er, shapely.get_x(P), shapely.get_y(P))
                bad = float((~okref).sum()*step)
                side[n]['unreferenced_mm'] += bad; L['unreferenced_mm'][n] += bad
        per = []
        for name, L in layers.items():
            li = LAYER_NAMES.index(name); w = float(np.median(sorted(L['widths']))); t = st['t_mm'][li]
            g = np.array(L['gaps']); s_ = float(np.median(g)) if len(g) else None
            row = dict(layer=name, widths_mm=sorted(L['widths']), gap_min_mm=round(float(g.min()), 4) if len(g) else None,
                       gap_median_mm=round(s_, 4) if s_ is not None else None, gap_max_mm=round(float(g.max()), 4) if len(g) else None,
                       length_mm={k: round(v, 3) for k, v in L['length_mm'].items()},
                       unreferenced_mm={k: round(v, 3) for k, v in L['unreferenced_mm'].items()})
            if s_ is not None:
                if li in (0, 5):
                    hh = st['gap_mm'][0 if li == 0 else 4]; er = st['eps'][0 if li == 0 else 4]
                    z0 = 87/math.sqrt(er + 1.41)*math.log(5.98*hh/(.8*w + t)); zd = 2*z0*(1 - .48*math.exp(-.96*s_/hh))
                    eeff = (er + 1)/2 + (er - 1)/2/math.sqrt(1 + 12*hh/w)
                    row.update(model='edge-coupled microstrip, IPC-2141: Z0=87/sqrt(er+1.41) ln(5.98h/(0.8w+t)), Zdiff=2Z0(1-0.48exp(-0.96s/h)); solder mask ignored',
                               h_mm=round(hh, 4), er=round(er, 2))
                else:
                    h1, h2 = st['gap_mm'][li - 1], st['gap_mm'][li]; b = h1 + h2 + t
                    er = (st['eps'][li-1]*h1 + st['eps'][li]*h2)/(h1 + h2)
                    z0 = 60/math.sqrt(er)*math.log(1.9*b/(.8*w + t)); zd = 2*z0*(1 - .347*math.exp(-2.9*s_/b)); eeff = er
                    row.update(model='edge-coupled stripline, IPC-2141: Z0=60/sqrt(er) ln(1.9b/(0.8w+t)), Zdiff=2Z0(1-0.347exp(-2.9s/b)), b=h1+h2+t',
                               h_mm=[round(h1, 4), round(h2, 4)], er=round(er, 2))
                row.update(z0_ohm=round(z0, 1), zdiff_ohm=round(zd, 1), eps_eff=round(eeff, 3))
            per.append(row)
        la, lb = side[nets[0]]['length_mm'], side[nets[1]]['length_mm']
        ee = max((r.get('eps_eff', 4.4) for r in per), default=4.4)
        r = dict(name=pr.get('name', '/'.join(nets)), nets=nets, sides=side, skew_mm=round(abs(la - lb), 3),
                 skew_ps=round(abs(la - lb)*1e-3*math.sqrt(ee)/2.998e8*1e12, 2), coupled_threshold_gap_mm=thr, layers=per,
                 reference_nets=refpat,
                 method='track centre lines sampled every 0.1 mm; edge gap to the nearest other-net track on the same layer; '
                        'reference = filled reference-net zone on an adjacent copper layer covering the trace eroded by w/2 + dielectric height; '
                        'lengths exclude via barrels.')
        zs = [x['zdiff_ohm'] for x in per if 'zdiff_ohm' in x]
        if pr.get('target_ohm') and zs:
            tol = float(pr.get('tolerance', .1)); tg = float(pr['target_ohm'])
            r['pass_impedance'] = all(abs(z - tg) <= tol*tg for z in zs)
        if 'max_skew_mm' in pr: r['pass_skew'] = r['skew_mm'] <= float(pr['max_skew_mm'])
        out.append(r)
    return out


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, epilog='spec keys (all optional):\n' + SPEC_DOC,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board', type=Path); ap.add_argument('--spec', type=Path); ap.add_argument('--pcb', type=Path)
    ap.add_argument('--out', type=Path); ap.add_argument('--no-map', action='store_true')
    a = ap.parse_args()
    cfg = {}; cfg_pairs = []; stale = None
    t0 = time.time()
    if a.board.suffix == '.kicad_pcb':
        pcb_path = a.board; outdir = a.board.parent
    elif (a.board/'parts.csv').exists():
        c = Contract(a.board); pcb_path = c.pcb; outdir = c.out; cfg = c.config; cfg_pairs = c.pairs; stale = c.stale
    else:
        outdir = a.board; pcb_path = a.board/f'{a.board.name}.kicad_pcb'
        if (a.board/'layout.json').exists(): cfg = json.loads((a.board/'layout.json').read_text())
        cfg_pairs = cfg.get('pairs', [])
    pcb_path = a.pcb or pcb_path
    spec_path = a.spec or next((p for p in (outdir/'post-spec.json', a.board/'post-spec.json') if p.exists()), None)
    spec = json.loads(Path(spec_path).read_text()) if spec_path else {}
    spec['_temp'] = float(spec.get('temperature_c', 100))
    rho = RHO20*(1 + ALPHA*(spec['_temp'] - 20)); plating = float(spec.get('plating_um', 18))*1e-3
    B = Board(pcb_path, float(spec.get('cell_mm', .2)))
    res = dict(board=str(pcb_path), board_sha256=hashfile(pcb_path), spec=str(spec_path) if spec_path else None,
               spec_sha256=hashfile(spec_path) if spec_path else None, contract_stale=stale,
               zone_fill_seconds=round(B.fill_s, 1),
               assumptions=dict(rho20_ohm_m=RHO20, alpha_per_k=ALPHA, temperature_c=spec['_temp'], rho_ohm_m=rho, plating_um=plating*1e3,
                                stackup_source=B.st['source'], copper_um=(B.st['t_mm']*1e3).round(1).tolist(),
                                dielectric_mm=B.st['gap_mm'].round(4).tolist(), dielectric_er=B.st['eps'].round(2).tolist(),
                                cell_mm=B.h, contact='terminal pads and via rings are equipotential contacts (20 squares^-1 per cell)',
                                dc_limits='2-D sheet per layer (current uniform through copper thickness), cell-averaged coverage; tracks narrower '
                                          'than ~2 cells and diagonal tracks are approximate; current density peaks at re-entrant corners are grid dependent; '
                                          'cells under terminal pads are excluded from the peak; 45-degree tracks read high '
                                          '(+7 % resistance at 5 cells per width, +20 % at 2.5); non-terminal plated holes are '
                                          'modelled as bare plating (pins ignored).'))
    dc, q = dc_check(B, spec, rho, plating); res['dc'] = dc
    res['series'], part_heat = series_check(spec, dc)
    if spec.get('dc') or spec.get('thermal'):
        res['thermal'], T = thermal_check(B, spec, q, part_heat)
        amb = float(spec.get('ambient_c', 40)); res['thermal']['ambient_c'] = amb
        res['thermal']['hot_copper_c'] = round(amb + res['thermal']['peak_rise_c'], 1)
        res['thermal']['resistivity_temperature_conservative'] = amb + res['thermal']['peak_rise_c'] <= spec['_temp']
        if 'max_rise_c' in spec.get('thermal', {}): res['thermal']['pass'] = res['thermal']['peak_rise_c'] <= float(spec['thermal']['max_rise_c'])
        if not a.no_map:
            mp = (a.out.parent if a.out else outdir)/'post-thermal.png'
            save_map(T, mp); res['thermal']['map_png'] = str(mp)
    res['isolation'] = isolation_check(B, spec, cfg)
    res['loops'] = loop_check(B, spec, plating)
    res['rails'] = rail_check(B, spec, plating)
    res['pairs'] = pair_check(B, spec, cfg_pairs)
    res['seconds'] = round(time.time() - t0, 1)
    target = a.out or outdir/'post.json'
    text = json.dumps(res, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else float(o)) + '\n'
    Path(target).write_text(text)
    report(res, target)
    return 0


def report(r, target):
    p = print
    p(f"post-layout: {r['board']}  ({r['seconds']} s, {r['assumptions']['temperature_c']} C copper)")
    for d in r['dc']:
        p(f"DC {d['net']}: loss {d['total_loss_w']} W; vias max {d['vias']['max_a']} A ({len(d['vias']['over_limit'])} over limit)")
        for e in d['errors']: p('   ERROR', e)
        for x in d['layers']:
            if x['loss_w'] > 0: p(f"   {x['layer']:7s} peak {x['peak_a_mm2']:8.2f} A/mm2 at {x['at_mm']}  loss {x['loss_w']} W")
        for x in d['paths']:
            if 'error' in x: continue
            n = x['narrowest']
            p(f"   path {x['name']}: {x['amps']} A  R {x['resistance_mohm']} mohm  drop {x['drop_combined_mv']} mV  "
              f"narrowest {n.get('area_mm2')} mm2 at {n.get('at_mm')}  IPC-2221 {n.get('ipc2221_rise_c')} C / 2152-fit {n.get('ipc2152_fit_rise_c')} C")
    for s in r['series']: p(f"SERIES {s['name']}: {s['amps']} A drop {s['drop_mv']} mV" + (f" ({s['drop_percent']} %)" if 'drop_percent' in s else ''))
    if 'thermal' in r:
        t = r['thermal']; p(f"THERMAL peak rise {t['peak_rise_c']} C at {t['at_mm']} (heat {t['total_heat_w']} W, h {t['h_w_m2k']} W/m2K)")
    for s in r['isolation']:
        m = s['minimum'] or {}
        p(f"ISOLATION {s['name']}: min {m.get('distance_mm')} mm {m.get('layer_a')}/{m.get('layer_b')} at {m.get('at_a')} "
          f"required {s['required_mm']}  {'PASS' if s['pass'] else 'FAIL'}; unplated holes {len(s['unplated_holes'])}")
    for s in r['loops']: p(f"LOOP {s['name']}: {s['area_mm2']} mm2, ~{s['inductance_nh']} nH")
    for s in r['rails']: p(f"RAIL {s['name']}: worst |Z| {s['worst_ohm']} ohm at {s['worst_hz']:.3g} Hz vs {s['target_ohm']}")
    for s in r['pairs']:
        if 'error' in s: p(f"PAIR {s['name']}: {s['error']}"); continue
        p(f"PAIR {s['name']}: skew {s['skew_mm']} mm; " + '; '.join(
            f"{x['layer']} w {x['widths_mm']} gap {x['gap_median_mm']} Zdiff {x.get('zdiff_ohm')} unref {x['unreferenced_mm']}" for x in s['layers']))
    p(f'wrote {target}')


if __name__ == '__main__':
    sys.exit(main())
