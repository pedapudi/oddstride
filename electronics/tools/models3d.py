#!/usr/bin/env python3
"""Review 3D models for footprints that have none, so board renders show what each part is.

Each model is built in footprint-local coordinates. Its outline comes from the footprint itself: the F.Fab body
outline (falling back to the pads), the pad positions and the mating side. A short style table adds only what the
footprint cannot say: height, material colour and the few features that make a part recognisable, such as a
connector's mating face, a fuse's rating colour or an inductor's terminals. Heights come from the footprint
description or the maker's sheet; the ones marked "est." are estimates. These are review models, not mechanical
references.

usage (from electronics/):
  tools/.venv/bin/python tools/models3d.py build  <board> ...   write models for footprints without one
  tools/.venv/bin/python tools/models3d.py attach <board> ...   also add the model references to the board files
  tools/.venv/bin/python tools/models3d.py review-copy <dir> <board> ...   render copies with every fitted part shown
Boards are names under tools/out/ (pdn, pdn2, breakout6, logic). Models go to 3d/tinfox.3dshapes/.
"""
import math, os, re, sys
from pathlib import Path
import pcbnew

E = Path(__file__).resolve().parents[1]
OUT = E / '3d' / 'tinfox.3dshapes'
REF = '${KIPRJMOD}/../../../3d/tinfox.3dshapes/'
KDIR = '/usr/share/kicad/3dmodels'

# ---------------------------------------------------------------- materials (diffuse rgb, specular, shininess)
M = dict(
    nylon_y=((0.95, 0.74, 0.10), 0.25, 0.3), nylon_w=((0.92, 0.90, 0.82), 0.15, 0.2),
    black=((0.07, 0.07, 0.08), 0.25, 0.3), dark=((0.02, 0.02, 0.02), 0.05, 0.1),
    ferrite=((0.20, 0.20, 0.22), 0.15, 0.2), ferrite_top=((0.30, 0.30, 0.32), 0.15, 0.2),
    tin=((0.80, 0.80, 0.82), 0.8, 0.6), gold=((0.86, 0.68, 0.26), 0.8, 0.6),
    brass=((0.80, 0.63, 0.30), 0.7, 0.5), copper=((0.80, 0.45, 0.24), 0.7, 0.5),
    alloy=((0.62, 0.60, 0.56), 0.6, 0.5), green_tb=((0.09, 0.48, 0.26), 0.2, 0.3),
    sleeve=((0.34, 0.20, 0.46), 0.4, 0.4), pcb_x=((0.10, 0.12, 0.16), 0.3, 0.3),
    white=((0.95, 0.95, 0.94), 0.2, 0.3), lens=((0.85, 0.95, 0.85), 0.9, 0.9),
    ptc=((0.78, 0.74, 0.36), 0.2, 0.3), grey=((0.55, 0.55, 0.56), 0.3, 0.3),
    module_pcb=((0.08, 0.30, 0.20), 0.2, 0.3),
)
# ATO blade fuse body colours by rating (SAE J1284 / ISO 8820 convention)
ATO = {5: (0.82, 0.66, 0.42), 7.5: (0.45, 0.25, 0.12), 10: (0.85, 0.10, 0.10), 15: (0.15, 0.35, 0.85),
       20: (0.95, 0.85, 0.10), 25: (0.92, 0.92, 0.90), 30: (0.15, 0.65, 0.20), 35: (0.10, 0.55, 0.60),
       40: (0.98, 0.55, 0.10)}

# ---------------------------------------------------------------- 2D outlines and extrusion


def rect(cx, cy, w, h):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def rrect(cx, cy, w, h, r, n=5):
    r = max(0.0, min(r, w / 2 - 1e-3, h / 2 - 1e-3))
    if r <= 0:
        return rect(cx, cy, w, h)
    pts = []
    for qx, qy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ox, oy = cx + qx * (w / 2 - r), cy + qy * (h / 2 - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((ox + r * math.cos(a), oy + r * math.sin(a)))
    return pts


def circle(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def hexagon(cx, cy, af):
    r = af / math.sqrt(3)
    return [(cx + r * math.cos(math.radians(30 + 60 * k)), cy + r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]


def dshape(cx, cy, w, h, c):
    """Rectangle w x h with the two corners on the -u side chamfered by c: the keyed face of an XT plug."""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return [(x0 + c, y0), (x1, y0), (x1, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


class Model:
    def __init__(self):
        self.shapes = []

    def prism(self, poly, w0, w1, mat, axis='z', alpha=0.0):
        """Extrude a closed outline (u, v) from w0 to w1. axis z: (u, v) = (x, y); axis y: (u, v) = (x, z), w = y;
        axis x: (u, v) = (y, z), w = x. Footprint coordinates: x right, y down, z up."""
        def p3(u, v, w):
            return {'z': (u, v, w), 'y': (u, w, v), 'x': (w, u, v)}[axis]
        n = len(poly)
        pts = [p3(u, v, w0) for u, v in poly] + [p3(u, v, w1) for u, v in poly]
        poly_ccw = sum(poly[k][0] * poly[(k + 1) % n][1] - poly[(k + 1) % n][0] * poly[k][1] for k in range(n)) > 0
        faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]                 # bottom faces -w, top +w
        faces += [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]      # outward for a CCW outline
        # Outward normals survive two handedness flips: the axis mapping (odd for 'y') and the y negation on output.
        if (not poly_ccw) ^ (axis != 'y'):
            faces = [f[::-1] for f in faces]
        self.shapes.append((pts, faces, mat, alpha))

    def vrml(self):
        out = ['#VRML V2.0 utf8', '# Tinfox review model, generated by electronics/tools/models3d.py',
               'Transform { scale 0.3937008 0.3937008 0.3937008 children [']
        for pts, faces, mat, alpha in self.shapes:
            (r, g, b), spec, shin = M[mat] if isinstance(mat, str) else (mat, 0.3, 0.4)
            co = ' '.join(f'{x:.3f} {-y:.3f} {z:.3f},' for x, y, z in pts)
            fi = ' '.join(' '.join(map(str, f)) + ' -1,' for f in faces)
            out.append(
                f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {r} {g} {b} '
                f'specularColor {spec} {spec} {spec} shininess {shin} transparency {alpha} }} }} '
                f'geometry IndexedFaceSet {{ solid FALSE creaseAngle 0.7 coord Coordinate {{ point [ {co} ] }} '
                f'coordIndex [ {fi} ] }} }}')
        out.append('] }')
        return '\n'.join(out) + '\n'

# ---------------------------------------------------------------- footprint geometry


class Geo:
    """Footprint-local geometry: body box (F.Fab, else pads), pads, value, description."""

    def __init__(self, fp):
        f = pcbnew.FOOTPRINT(fp)
        if f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(0)
        f.SetPosition(pcbnew.VECTOR2I(0, 0))
        mm = pcbnew.ToMM
        self.pads = []
        for p in f.Pads():
            s = p.GetSize(pcbnew.F_Cu) if hasattr(p, 'GetSize') else p.GetSize()
            self.pads.append((p.GetNumber(), mm(p.GetPosition().x), mm(p.GetPosition().y), mm(s.x), mm(s.y)))
        boxes = {}
        for it in f.GraphicalItems():
            ln = it.GetLayerName()
            if ln in ('F.Fab', 'F.CrtYd'):
                bb = it.GetBoundingBox()
                b = (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
                o = boxes.get(ln)
                boxes[ln] = b if o is None else (min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3]))
        pb = self.padbox()
        self.body = boxes.get('F.Fab') or (pb if pb else boxes.get('F.CrtYd', (-1, -1, 1, 1)))
        self.crtyd = boxes.get('F.CrtYd', self.body)
        self.value = fp.GetValue()
        self.descr = fp.GetLibDescription()

    def padbox(self, numbered=False):
        ps = [p for p in self.pads if not numbered or p[0] not in ('', 'MP')]
        if not ps:
            return None
        return (min(x - w / 2 for _, x, y, w, h in ps), min(y - h / 2 for _, x, y, w, h in ps),
                max(x + w / 2 for _, x, y, w, h in ps), max(y + h / 2 for _, x, y, w, h in ps))

    def wh(self, b=None):
        x0, y0, x1, y1 = b or self.body
        return (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0

    def mating_side(self):
        """A right-angle connector's pins sit at its rear edge; the mating face is the opposite edge."""
        ps = [p for p in self.pads if p[0] not in ('', 'MP')] or self.pads
        cx = sum(p[1] for p in ps) / len(ps)
        cy = sum(p[2] for p in ps) / len(ps)
        x0, y0, x1, y1 = self.body
        d = {'-x': cx - x0, '+x': x1 - cx, '-y': cy - y0, '+y': y1 - cy}
        rear = min(d, key=d.get)
        return {'-x': '+x', '+x': '-x', '-y': '+y', '+y': '-y'}[rear]

    def pin1(self):
        for p in self.pads:
            if p[0] == '1':
                return p[1], p[2]
        return None

# ---------------------------------------------------------------- styles


def connector(g, m, H, mat, holes, hole_d, pitch=None, male=False, signal=None, cavity=None):
    """Right-angle connector: a rear block over the pins and a keyed shroud toward the mating face."""
    side = g.mating_side()
    x0, y0, x1, y1 = g.body
    ax = 'y' if side in ('-y', '+y') else 'x'
    lo, hi = (y0, y1) if ax == 'y' else (x0, x1)
    wlo, whi = (x0, x1) if ax == 'y' else (y0, y1)
    sgn = -1 if side[0] == '-' else 1
    face = lo if sgn < 0 else hi
    split = face - sgn * 0.45 * (hi - lo)
    back = hi if sgn < 0 else lo
    wc, ww = (wlo + whi) / 2, whi - wlo
    m.prism(rrect(wc, H / 2, ww, H, 0.6), min(back, split), max(back, split), mat, axis=ax)
    m.prism(dshape(wc, H / 2, ww * 0.94, H * 0.94, H * 0.28) if holes <= 2 else rrect(wc, H / 2, ww * 0.96, H * 0.96, 0.5),
            min(split, face), max(split, face), mat, axis=ax)
    # contacts seen in the mating face
    f2 = face + sgn * 0.06
    p = pitch or ww / (holes + 1)
    if cavity:
        rows, cols, rz = cavity
        for r in range(rows):
            for k in range(cols):
                u = wc + (k - (cols - 1) / 2) * p
                m.prism(rect(u, rz[r], hole_d, hole_d), min(face, f2), max(face, f2), 'dark', axis=ax)
        return
    for k in range(holes):
        u = wc + (k - (holes - 1) / 2) * p
        m.prism(circle(u, H / 2, hole_d / 2, 18), min(face, f2), max(face, f2), 'gold' if male else 'dark', axis=ax)
    if signal:
        for k in (-1, 1):
            m.prism(rect(wc + k * 1.0, H * 0.82, 0.8, 0.8), min(face, f2), max(face, f2), 'dark', axis=ax)


def chip(g, m, h, body=None, mat='black', leads=True):
    cx, cy, w, l = g.wh(body or g.body)
    m.prism(rrect(cx, cy, w, l, min(w, l) * 0.06), 0, h, mat)
    p1 = g.pin1()
    if p1:
        dx = cx - w / 2 + min(0.6, w * 0.18) if p1[0] < cx else cx + w / 2 - min(0.6, w * 0.18)
        dy = cy - l / 2 + min(0.6, l * 0.18) if p1[1] < cy else cy + l / 2 - min(0.6, l * 0.18)
        m.prism(circle(dx, dy, min(w, l) * 0.07, 14), h, h + 0.02, 'grey')
    if leads:
        x0, y0, x1, y1 = body or g.body
        for n, x, y, pw, ph in g.pads:
            if x - pw / 2 < x0 or x + pw / 2 > x1 or y - ph / 2 < y0 or y + ph / 2 > y1:
                m.prism(rect(x, y, pw * 0.8, ph * 0.8), 0, 0.2, 'tin')


def inductor(g, m, h, term='tin'):
    cx, cy, w, l = g.wh()
    m.prism(rrect(cx, cy, w, l, min(w, l) * 0.12), 0.05, h, 'ferrite')
    m.prism(rrect(cx, cy, w * 0.82, l * 0.82, min(w, l) * 0.1), h, h + 0.05, 'ferrite_top')
    for n, x, y, pw, ph in g.pads:
        m.prism(rect(x, y, pw, ph), 0, 0.45, term)


def ato_fuse(g, m):
    amps = re.search(r'([\d.]+)\s*A', g.value)
    # Breakout fuses carry no rating in their value (fitted per motor); Tinfox's RS06 legs take 40 A (D68).
    col = ATO.get(float(amps.group(1)) if amps else 40, (0.6, 0.6, 0.6))
    for s in (-1, 1):                       # blades, 2.05 to 7.25 mm from the centre (footprint description)
        m.prism(rect(s * 4.65, 0, 5.2, 0.64), 0.8, 8.0, 'tin')
    m.prism(rrect(0, 0, 19.1, 5.1, 0.8), 7.0, 17.6, col, alpha=0.18)
    m.prism(rrect(0, 0, 18.6, 4.6, 0.8), 17.6, 19.0, tuple(c * 0.8 for c in col))
    for s in (-1, 1):                       # exposed test points in the top
        m.prism(rect(s * 4.65, 0, 2.0, 1.4), 19.0, 19.05, 'tin')


def ato_clip(g, m, left):
    cx, cy, w, l = g.wh()
    t, H = 0.5, 8.0                         # est. clip height
    back = cx - w / 2 if left else cx + w / 2 - t
    m.prism(rect(back + t / 2, cy, t, l), 0, H, 'tin')
    for s in (-1, 1):
        m.prism(rect(cx, cy + s * (l / 2 - t / 2), w, t), 0, H, 'tin')


def style(name, g):
    m = Model()
    cx, cy, w, l = g.wh()
    if name in ('XT60PW-F', 'XT60PW-M'):
        connector(g, m, 8.1 if name.endswith('F') else 8.4, 'nylon_y', 2, 3.6, pitch=7.2, male=name.endswith('M'))
    elif name == 'XT30PW-M':
        connector(g, m, 5.2, 'nylon_y', 2, 2.0, pitch=5.0, male=True)            # height est. from XT30PW-M
    elif name == 'XT30PW-F':
        connector(g, m, 5.2, 'nylon_y', 2, 2.0, pitch=5.0)                       # height est. from XT30PW-M
    elif name.startswith('XT30PW-2P2'):
        connector(g, m, 5.2, 'nylon_y', 2, 2.0, pitch=5.0, male=True, signal=True)
    elif name.startswith('Molex_Mini-Fit_Jr_5569'):
        H = 12.9                                                              # est.
        connector(g, m, H, 'nylon_w', 8, 3.0, pitch=4.2, cavity=(2, 8, (H * 0.3, H * 0.68)))
    elif name == 'FUSE_ATO_BODY':
        ato_fuse(g, m)
    elif name in ('FUSE_CLIP_ATO_L', 'FUSE_CLIP_ATO_R'):
        ato_clip(g, m, name.endswith('L'))
    elif name == 'IND_SER2918H':
        inductor(g, m, 18.0, 'copper')                                        # est. height
    elif name in ('IND_CDRH105', 'IND_SRP1265_Border025', 'IND_SRP1265', 'L_TaiTech_TMPC1265_13.5x12.5mm'):
        inductor(g, m, {'IND_CDRH105': 5.0, 'IND_SRP1265_Border025': 6.5, 'IND_SRP1265': 6.5}.get(name, 6.2))
    elif name.startswith('ESP32-C3-MINI-1') or name.startswith('ESP32-S3-MINI-1'):
        # 13.2 x 16.6 x 2.4 mm module (Espressif datasheet): green carrier, tin shield over the RF section,
        # bare carrier over the antenna end (the end nearest the board edge keepout, i.e. away from the pad mass)
        x0, y0, x1, y1 = g.body
        pys = [p[2] for p in g.pads]; ant_top = (sum(pys) / len(pys)) < (y0 + y1) / 2   # antenna opposite the pad centroid (footprint y down)
        m.prism(rect(cx, cy, x1 - x0, y1 - y0), 0, 0.8, 'module_pcb')
        ant = 4.0
        sy0, sy1 = (y0, y1 - ant) if ant_top else (y0 + ant, y1)
        m.prism(rect(cx, (sy0 + sy1) / 2, x1 - x0 - 0.8, sy1 - sy0 - 0.8), 0.8, 2.4, 'tin')
    elif name.startswith('QFN'):
        chip(g, m, 0.9)
    elif name.startswith('R_2512'):
        for n, x, y, pw, ph in g.pads:
            m.prism(rect(x, y, pw, ph), 0, 0.45, 'tin')
        m.prism(rect(cx, cy, 6.3, 3.2), 0.1, 0.65, 'alloy')
    elif name == 'Infineon_PG-TDSON-8_6.15x5.15mm':
        chip(g, m, 1.0, body=(cx - 2.6, cy - 3.0, cx + 2.6, cy + 3.0))
        m.prism(rect(cx + 2.0, cy, 1.4, 4.2), 0, 0.25, 'tin')                # drain tab side
    elif name.startswith(('VQFN', 'WQFN', 'Texas_RNN', 'VSSOP')):
        chip(g, m, 1.1 if name.startswith('VSSOP') else 0.9)
    elif name == 'CP_D8_H9':
        m.prism(rrect(cx, cy, 8.3, 8.3, 1.0), 0, 0.6, 'black')
        m.prism(circle(cx, cy, 4.0), 0.6, 8.5, 'sleeve')
        m.prism(circle(cx, cy, 3.85), 8.5, 9.0, 'tin')
        p1 = g.pin1() or (cx + 3.4, cy)
        m.prism(rect(cx + (2.2 if p1[0] < cx else -2.2), cy, 1.2, 4.0), 8.6, 9.02, 'black')
    elif name == 'SHUNT_ASR5_KELVIN':
        for n, x, y, pw, ph in g.pads:
            if pw * ph > 4:
                m.prism(rect(x, y, pw, ph), 0, 0.5, 'tin')
        m.prism(rect(cx, cy, 8.0, 5.0), 0.5, 1.1, 'alloy')
    elif name == 'LINK_M5_STANDOFF':
        m.prism(hexagon(0, 0, 8.0), 0, 10.0, 'brass')
        m.prism(circle(0, 0, 2.5, 18), 10.0, 10.05, 'dark')
    elif name == 'KF128-2.54-2P':
        m.prism(rrect(cx, cy, w, l, 0.4), 0, 8.5, 'green_tb')                  # est. height
        for n, x, y, pw, ph in g.pads:
            m.prism(circle(x, cy, 0.9, 16), 8.5, 8.6, 'tin')
            m.prism(rect(x, cy - l / 2, 1.6, 0.1), 2.0, 4.0, 'dark')
    elif name == 'KF950-9.5-2P':
        m.prism(rrect(cx, cy, w, l, 0.5), 0, 9.5, 'black')                     # est. height
        xs = sorted({round(p[1], 2) for p in g.pads if p[0] not in ('', 'MP')})
        for x in xs:
            m.prism(circle(x, cy, 3.0, 20), 9.5, 10.4, 'tin')
        for k in range(len(xs) + 1):
            xb = (xs[0] - 4.75) + 9.5 * k
            if cx - w / 2 <= xb <= cx + w / 2:
                m.prism(rect(xb, cy, 1.2, l), 9.5, 13.0, 'black')
    elif name == 'PAC05_Vertical_7.62':
        p = sorted(g.pads, key=lambda q: q[0])
        (n1, x1, y1, _, _), (n2, x2, y2, _, _) = p[0], p[-1]
        m.prism(circle(x1, y1, 2.0), 0.5, 8.0, (0.35, 0.55, 0.45))
        m.prism(circle(x2, y2, 0.3, 10), 0, 8.4, 'tin')
        m.prism(rect((x1 + x2) / 2, (y1 + y2) / 2, abs(x2 - x1) + 0.6 or 0.6, abs(y2 - y1) + 0.6 or 0.6), 8.0, 8.6, 'tin')
    elif name == 'SK12D07VG3':
        bx0, by0, bx1, by1 = g.body
        m.prism(rect(cx, cy, w, l), 0, 3.5, 'tin')
        m.prism(rect(cx, by0 - 0.75, 1.5, 1.5), 1.0, 2.5, 'black')
    elif name.startswith('PogoPin'):
        m.prism(circle(0, 0, 1.0, 18), 0, 7.0, 'gold')
        m.prism(circle(0, 0, 0.6, 16), 7.0, 12.0, 'gold')
        m.prism(circle(0, 0, 0.35, 12), 12.0, 12.5, 'gold')
    elif name == 'XIAO_Socket_Row_Assembly':
        long_x = w >= l
        m.prism(rect(cx, cy, w, l), 0, 8.5, 'black')
        for k in range(7):
            u = (k - 3) * 2.54
            m.prism(rect(cx + (u if long_x else 0), cy + (0 if long_x else u), 1.0, 1.0), 8.5, 8.52, 'dark')
    elif name == 'XIAO_Socket_2x7_StrapSlots':
        z = 11.0                            # module on its header, seated on the 8.5 mm sockets
        m.prism(rrect(0, 0, 21.0, 17.8, 1.0), z, z + 1.0, 'pcb_x')
        m.prism(rect(-2.0, 0, 12.0, 10.0), z + 1.0, z + 3.0, 'tin')
        m.prism(rrect(9.3, 0, 7.3, 8.9, 1.2), z + 1.0, z + 4.2, 'tin')
        m.prism(rect(12.0, 0, 0.1, 7.0), z + 1.5, z + 3.7, 'dark')
    elif name == 'LED_TJ-S1615SW6':
        m.prism(rect(cx, cy, 1.6, 1.5), 0, 0.4, 'white')
        m.prism(rect(cx, cy, 1.3, 1.2), 0.4, 0.6, 'lens', alpha=0.4)
    elif name.startswith('USB_C'):
        # Top-mount 16-pin receptacle (HRO TYPE-C-31-M-12 drawing): a stadium-section steel shell 8.94 wide,
        # 3.26 high and 7.35 long, extruded along the mating axis; the 8.34 x 2.56 mouth and the 6.69 x 0.7
        # tongue show on the front face.
        side = g.mating_side()
        L, W, H = 7.35, 8.94, 3.26
        out = -1 if side == '-y' else 1                 # direction from the shell towards the plug
        fy, by = cy + out * L / 2, cy - out * L / 2
        m.prism(rrect(cx, H / 2, W, H, H / 2, 10), min(fy, by), max(fy, by), 'tin', axis='y')
        m.prism(rrect(cx, H / 2, 8.34, 2.56, 1.28, 10), min(fy, fy + out * 0.03), max(fy, fy + out * 0.03), 'dark', axis='y')
        m.prism(rect(cx, H / 2, 6.69, 0.7), min(fy, fy + out * 0.06), max(fy, fy + out * 0.06), 'black', axis='y')
        for k in range(12):                             # contact rows on the tongue
            u = cx + (k - 5.5) * 0.5
            for zc in (H / 2 + 0.36, H / 2 - 0.36):
                m.prism(rect(u, zc, 0.25, 0.04), min(fy, fy + out * 0.07), max(fy, fy + out * 0.07), 'gold', axis='y')
    elif name.startswith('Fuse_1812'):
        m.prism(rect(cx, cy, 3.2, 3.2), 0, 1.2, 'ptc')
        for s in (-1, 1):
            m.prism(rect(cx + s * 2.0, cy, 0.7, 3.2), 0, 1.25, 'tin')
    elif name.startswith('SW_Push_1P1T_XKB_TS-1187A'):
        m.prism(rect(cx, cy, 5.1, 5.1), 0, 1.0, 'tin')
        m.prism(circle(cx, cy, 1.25, 20), 1.0, 1.5, 'black')
    else:
        return None
    return m


SKIP = ('MountingHole', 'TestPoint', 'WireTap', 'Fiducial')

# ---------------------------------------------------------------- board scanning and attaching


def resolves(path):
    p = path.replace('${KICAD9_3DMODEL_DIR}', KDIR).replace('${KICAD8_3DMODEL_DIR}', KDIR)
    return os.path.exists(p) or os.path.exists(p.rsplit('.', 1)[0] + '.wrl')


def model_name(fp):
    n = fp.GetFPIDAsString().split(':')[-1]
    if n == 'FUSE_ATO_BODY':
        a = re.search(r'([\d.]+)\s*A', fp.GetValue())
        n += f'_{a.group(1)}A' if a else ''
    return n


def build(board):
    b = pcbnew.LoadBoard(str(E / 'tools/out' / board / f'{board}.kicad_pcb'))
    OUT.mkdir(parents=True, exist_ok=True)
    made, none = {}, set()
    for fp in b.GetFootprints():
        n = fp.GetFPIDAsString().split(':')[-1]
        if n.startswith(SKIP) or any(resolves(m.m_Filename) for m in fp.Models()):
            continue
        mn = model_name(fp)
        if mn in made or mn in none:
            continue
        m = style(n, Geo(fp))
        if m is None:
            none.add(mn)
            continue
        (OUT / f'{mn}.wrl').write_text(m.vrml())
        made[mn] = True
    print(board, 'models:', ', '.join(sorted(made)) or '-', '| no style:', ', '.join(sorted(none)) or '-')
    return set(made)


def attach(board, names, path=None, prefix=REF):
    """Insert a model reference into each footprint block that has no resolvable model (text edit, minimal diff).
    path and prefix let review_copy attach to its copy (absolute model paths) without touching the adopted board."""
    path = Path(path) if path else E / 'tools/out' / board / f'{board}.kicad_pcb'
    t = path.read_text()
    b = pcbnew.LoadBoard(str(path))
    want = {}
    for fp in b.GetFootprints():
        mn = model_name(fp)
        if mn in names and not any(resolves(m.m_Filename) for m in fp.Models()):
            want[fp.m_Uuid.AsString()] = mn
    out, i, added = [], 0, 0
    for mt in re.finditer(r'\n\t\(footprint "', t):
        s = mt.start() + 2
        depth, j, q = 0, s, False
        while True:
            c = t[j]
            if c == '"' and t[j - 1] != '\\':
                q = not q
            elif not q:
                depth += c == '('
                depth -= c == ')'
                if depth == 0:
                    break
            j += 1
        blk = t[s:j]
        u = re.search(r'\n\t\t\(uuid "([^"]+)"\)', blk)
        if u and u.group(1) in want and 'tinfox.3dshapes' not in blk:
            out += [t[i:j], f'\t(model "{prefix}{want[u.group(1)]}.wrl"\n\t\t\t(offset\n\t\t\t\t(xyz 0 0 0)\n\t\t\t)\n'
                    f'\t\t\t(scale\n\t\t\t\t(xyz 1 1 1)\n\t\t\t)\n\t\t\t(rotate\n\t\t\t\t(xyz 0 0 0)\n\t\t\t)\n\t\t)\n\t']
            i, added = j, added + 1
    out.append(t[i:])
    path.write_text(''.join(out))
    print(board, 'attached', added)


def review_copy(board, folder):
    """A render copy for review images: model paths made absolute (the copy lives elsewhere) and the dnp flag
    cleared, so user-fitted parts (fuses, link standoffs) show as on an assembled board."""
    t = (E / 'tools/out' / board / f'{board}.kicad_pcb').read_text()
    t = t.replace(REF, str(OUT) + '/').replace(' dnp)', ')')
    dst = Path(folder) / f'{board}.kicad_pcb'
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(t)
    attach(board, build(board), dst, str(OUT) + '/')   # parts on a board adopted before its models were attached still show
    print(dst)


if __name__ == '__main__':
    cmd, boards = sys.argv[1], sys.argv[2:]
    if cmd == 'review-copy':
        for bd in boards[1:]:
            review_copy(bd, boards[0])
        sys.exit()
    for bd in boards:
        names = build(bd)
        if cmd == 'attach':
            attach(bd, names)
