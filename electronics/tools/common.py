"""Contract loading and shared KiCad operations. All output stays beside these tools."""
from __future__ import annotations
import csv, fnmatch, hashlib, json, os, re, subprocess, sys, uuid
from pathlib import Path
import pcbnew as pcb
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent
WORK = ROOT / '.work'
WORK.mkdir(exist_ok=True)
os.environ.update(TMPDIR=str(WORK), XDG_CONFIG_HOME=str(WORK/'config'),
                  XDG_CACHE_HOME=str(ROOT/'.cache'), XDG_DATA_HOME=str(WORK/'data'),
                  PYTHONDONTWRITEBYTECODE='1')
LAYERS = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu)
LAYER_NAMES = ('F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu')
CAP_URL = 'https://jlcpcb.com/capabilities/pcb-capabilities'
COPPER_URL = 'https://jlcpcb.com/help/article/jlcpcb-copper-weight'
RULES = dict(track=.16, clearance=.16, via=.60, drill=.30, ring=.15,
             hole_clearance=.30, hole_to_hole=.25, edge=.30)
HEADERS = {
 'parts': 'ref,value,mpn,lcsc,footprint,subsystem,populate,class,notes',
 'netlist': 'ref,pad,pin_name,net',
 'subsystems': 'subsystem,title,edge,neighbors,notes',
 'netclasses': 'class,nets,current_a,track_mm,clearance_mm,via_drill_mm,via_dia_mm,method,pair,impedance_ohm,notes'}

# Six-layer stack, JLC06161H-7628 topology, 1.6 mm finished. Copper weight is set per board by
# "copper_oz": [outer, inner] in the board's layout.json; the default 2/1 oz is the core's (D79, 60 A).
# DIELECTRIC_2_1 is the dielectric that makes 1.6 mm with 2/1 oz copper. Thinner copper keeps the
# 1.6 mm finish by scaling every dielectric layer in proportion. That is an estimate: the fabricator's
# build sets the real values (D6).
OZ_MM = .035
DIELECTRIC_2_1 = (.180, .400, .140, .400, .180)
MASK_MM, FINISHED_MM = .01, 1.6

def copper_oz(config):
    outer, inner = config.get('copper_oz', (2, 1))
    return float(outer), float(inner)

def stack(outer_oz, inner_oz):
    """Copper and dielectric thicknesses in mm, top to bottom."""
    copper = [outer_oz*OZ_MM] + [inner_oz*OZ_MM]*4 + [outer_oz*OZ_MM]
    k = (FINISHED_MM - 2*MASK_MM - sum(copper))/sum(DIELECTRIC_2_1)
    return [round(t, 4) for t in copper], [round(d*k, 4) for d in DIELECTRIC_2_1]

def stack_label(outer_oz, inner_oz):
    return f'JLC06161H-7628; {outer_oz:g} oz outer / {inner_oz:g} oz inner; 1.6 mm; verify dielectric build with fabricator'

def stackup_sexp(outer_oz, inner_oz):
    copper, die = stack(outer_oz, inner_oz)
    s = '(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))'
    for i, l in enumerate(LAYER_NAMES):
        s += f'(layer {q(l)} (type "copper") (thickness {copper[i]}))'
        if i < 5: s += (f'(layer "dielectric {i+1}" (type "{"core" if i in (1,3) else "prepreg"}") (thickness {die[i]}) '
                        f'(material "{"FR4" if i in (1,3) else "7628"}") (epsilon_r 4.4) (loss_tangent 0.02))')
    return s + '(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01)) (layer "B.SilkS" (type "Bottom Silk Screen")) (copper_finish "ENIG") (dielectric_constraints no))'

def restack(path, outer_oz, inner_oz):
    """Replace the stackup block and the Stackup property of a saved .kicad_pcb in place."""
    text = Path(path).read_text(); i = text.index('(stackup'); depth = 0
    for j in range(i, len(text)):
        depth += {'(': 1, ')': -1}.get(text[j], 0)
        if depth == 0: break
    text = text[:i] + stackup_sexp(outer_oz, inner_oz) + text[j+1:]
    text = re.sub(r'\(property "Stackup" "[^"]*"\)', f'(property "Stackup" {q(stack_label(outer_oz, inner_oz))})', text)
    Path(path).write_text(text)

def output(path):
    p = Path(path).resolve()
    if not p.is_relative_to(ROOT) or any(x in ('.git','.agents','.codex','.aws') for x in p.relative_to(ROOT).parts):
        raise ValueError(f'output must be inside electronics/tools: {p.name}')
    p.parent.mkdir(parents=True, exist_ok=True)
    return p

def dump(path, data):
    output(path).write_text(json.dumps(data, indent=2, sort_keys=True)+'\n')

def run(args, **kwargs):
    r = subprocess.run([str(a) for a in args], text=True, capture_output=True, **kwargs)
    if r.returncode:
        raise RuntimeError(f"command failed ({r.returncode}): {' '.join(str(a) for a in args)}\n{r.stdout}\n{r.stderr}")
    return r.stdout

def rows(path, header=None):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if header and reader.fieldnames != header.split(','):
            raise ValueError(f'{Path(path).name}: expected header {header}; got {reader.fieldnames}')
        result = [{k:(v or '').strip() for k,v in r.items()} for r in reader]
    if any(None in r for r in result):
        raise ValueError(f'{Path(path).name}: extra CSV columns')
    return result

def write_csv(path, headers, data):
    with output(path).open('w', newline='') as f:
        w=csv.writer(f); w.writerow(headers); w.writerows(data)

def nm(x): return pcb.FromMM(float(x))
def mm(x): return pcb.ToMM(x)
def vec(x,y): return pcb.VECTOR2I(nm(x),nm(y))
def electrical_pad(p): return p.CanHaveNumber() and any(p.IsOnLayer(l) for l in LAYERS)
def q(s): return json.dumps(str(s), ensure_ascii=False)
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL, 'electronics-tools/'+s))
def hashfile(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

class Contract:
    def __init__(self, directory):
        self.src = Path(directory).resolve()
        self.name = self.src.name
        for key,header in HEADERS.items(): setattr(self,key,rows(self.src/f'{key}.csv',header))
        self.notes=(self.src/'placement_notes.md').read_text()
        self.config={}
        cp=self.src/'board.json'
        if cp.exists(): self.config=json.loads(cp.read_text())
        for block in re.findall(r'```(?:json|pcb-layout)\s*\n(.*?)```',self.notes,re.S):
            self.config.update(json.loads(block))
        self.config.setdefault('size_mm', {'pdn':[95,78],'logic':[100,76]}.get(self.name,[100,78]))
        self.out=output(ROOT/'out'/self.name/'x').parent
        if (self.out/'layout.json').exists(): self.config.update(json.loads((self.out/'layout.json').read_text()))
        self.config.setdefault('layers',6)
        if self.config['layers'] != 6: raise ValueError('this generator requires six copper layers')
        self.byref={p['ref']:p for p in self.parts}
        self.pins={(p['ref'],p['pad']):p for p in self.netlist}
        if len(self.byref)!=len(self.parts) or len(self.pins)!=len(self.netlist):
            raise ValueError('duplicate reference or ref/pad row')
        if not self.parts or not self.netlist: raise ValueError('empty contract')
        subs={s['subsystem'] for s in self.subsystems}
        for p in self.parts:
            if p['subsystem'] not in subs: raise ValueError(f"unknown subsystem on {p['ref']}")
            if p['populate'] not in ('0','1'): raise ValueError(f"invalid populate on {p['ref']}")
        for p in self.netlist:
            if p['ref'] not in self.byref: raise ValueError(f"unknown ref {p['ref']}")
        self.nets=sorted({p['net'] for p in self.netlist if p['net']})
        self.classes={}
        for n in self.nets:
            matches=[r for r in self.netclasses if any(fnmatch.fnmatchcase(n,p) for p in r['nets'].split())]
            # Explicit classes override the catch-all; otherwise ambiguity is an error.
            specific=[r for r in matches if r['nets']!='*']
            matches=specific or matches
            if len(matches)>1: raise ValueError(f'ambiguous net class for {n}')
            r=matches[0] if matches else {}
            def v(k,d): return float(r.get(k) or d)
            self.classes[n]=dict(name=r.get('class','Default'), width=v('track_mm',.16),
                clearance=v('clearance_mm',.16), drill=v('via_drill_mm',.3), via=v('via_dia_mm',.6),
                current=v('current_a',0), method=r.get('method','track'), pair=r.get('pair',''),
                impedance=v('impedance_ohm',0), notes=r.get('notes',''))
            nc=self.classes[n]
            if nc['width']<.16 or nc['clearance']<.16 or nc['drill']<.3 or nc['via']<.6 or (nc['via']-nc['drill'])/2 < .15-1e-8:
                raise ValueError(f'{n}: requested class below conservative JLC process limits: {nc}')
            if nc['method'] not in ('track','pour','plane'): raise ValueError(f'{n}: invalid method')
        profiles={}
        for nc in self.classes.values():
            profiles.setdefault(nc['name'],set()).add(tuple(nc[k] for k in ('width','clearance','drill','via')))
        for nc in self.classes.values():
            if len(profiles[nc['name']])>1:
                values=tuple(nc[k] for k in ('width','clearance','drill','via'))
                nc['name']+='_'+hashlib.sha256(repr(values).encode()).hexdigest()[:6]
        self.gaps=[box(*g['rect_mm']) for g in self.config.get('isolation',[])]
        self.pairs=list(self.config.get('pairs',[]))
        groups={}
        for n,c in self.classes.items():
            if c['pair']: groups.setdefault(c['pair'],[]).append(n)
        for name,nets in groups.items():
            if not any(set(p['nets'])==set(nets) for p in self.pairs):
                families={name:nets}
                if len(nets)!=2:
                    families={}
                    for net in nets:
                        stem=re.sub(r'(^|_)(DP|DM|DN|H|L|P|N)(?=_|$)',r'\1PAIR',net)
                        if stem==net: stem=re.sub(r'[+-]$','PAIR',net)
                        families.setdefault(stem,[]).append(net)
                for family,members in families.items():
                    if len(members)!=2: raise ValueError(f'pair family {name}/{family} requires exactly two complementary nets')
                    self.pairs.append(dict(name=name if len(families)==1 else name+'_'+family,nets=sorted(members),gap_mm=.20,tolerance_mm=.10))
        self.out=output(ROOT/'out'/self.name/'x').parent
        self.pcb=self.out/f'{self.name}.kicad_pcb'
        self.nc_names={}
        if (self.out/'nc-map.json').exists():
            self.nc_names={(r['ref'],r['pad']):r['kicad_net'] for r in json.loads((self.out/'nc-map.json').read_text())}
        self.manifest=self.out/'manifest.json'
        if self.manifest.exists():
            old=json.loads(self.manifest.read_text())
            if old.get('inputs') != self.input_hashes():
                # gen.py refreshes this; downstream stages must not use stale contracts.
                self.stale=True
            else: self.stale=False
        else: self.stale=True

    def input_hashes(self):
        files=[self.src/f'{k}.csv' for k in HEADERS]+[self.src/'placement_notes.md']
        files+=sorted((self.src/'lib.pretty').glob('*.kicad_mod'))
        if (self.src/'board.json').exists(): files.append(self.src/'board.json')
        result={str(p.relative_to(self.src)):hashfile(p) for p in files}
        if (self.out/'layout.json').exists(): result['tools/layout.json']=hashfile(self.out/'layout.json')
        return result

    def require_fresh(self):
        if self.stale: raise ValueError('contract changed or generation missing; run gen.py again')

    def footprint(self, part):
        lib,name=part['footprint'].split(':',1)
        directory=self.src/'lib.pretty' if lib=='board' else Path('/usr/share/kicad/footprints')/(lib+'.pretty')
        f=pcb.FootprintLoad(str(directory),name)
        if f is None: raise ValueError(f"footprint unavailable: {part['ref']} {part['footprint']}")
        f.SetFPID(pcb.LIB_ID(lib,name)); f.SetReference(part['ref']); f.SetValue(part['value'])
        actual={p.GetNumber() for p in f.Pads()}
        expected={n for ref,n in self.pins if ref==part['ref']}
        if actual!=expected: raise ValueError(f"{part['ref']}: footprint pad mismatch; missing {sorted(actual-expected)}, extra {sorted(expected-actual)}")
        return f

    def board(self):
        self.require_fresh()
        return pcb.LoadBoard(str(self.pcb))


def shape(poly):
    polys=[]
    for i in range(poly.OutlineCount()):
        o=poly.Outline(i)
        exterior=[(mm(o.CPoint(j).x),mm(o.CPoint(j).y)) for j in range(o.PointCount())]
        holes=[]
        for h in range(poly.HoleCount(i)):
            v=poly.Hole(i,h); holes.append([(mm(v.CPoint(j).x),mm(v.CPoint(j).y)) for j in range(v.PointCount())])
        if len(exterior)>=3:
            outline = Polygon(exterior, holes)
            # KiCad fractures plane fills with coincident bridge edges.
            polys.append(outline if outline.is_valid else outline.buffer(0))
    return unary_union(polys) if polys else Polygon()

def pad_shape(p,layer=None):
    poly=pcb.SHAPE_POLY_SET()
    p.TransformShapeToPolygon(poly, layer if layer is not None else p.GetLayer(),0,nm(.002),pcb.ERROR_OUTSIDE)
    return shape(poly)

def nc_net_names(fp,num,base):
    """No-connect net names for the pads numbered num, in fp.Pads() order. Pads that touch are one terminal (TI's L-shaped
    corner pins) and share one net; separate pads (two mounting pegs) each get their own, so no copper is owed between."""
    pads=[p for p in fp.Pads() if p.GetNumber()==num]; shapes=[pad_shape(p) for p in pads]; group=list(range(len(pads)))
    for i in range(len(pads)):
        for j in range(i):
            if shapes[i].distance(shapes[j])<1e-6:
                gi,gj=group[i],group[j]; group=[gj if g==gi else g for g in group]
    order=sorted(set(group),key=group.index)
    return [base]*len(pads) if len(order)==1 else [f'{base}_{order.index(g)+1}' for g in group]

def courtyard(fp):
    fp.BuildCourtyardCaches()
    layer=pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd
    cy=shape(fp.GetCourtyard(layer))
    if cy.is_empty:
        polys=[pad_shape(p) for p in fp.Pads()]
        if polys: cy=unary_union(polys).convex_hull.buffer(.25)
    return cy

def overlaps(board):
    items=[(fp, courtyard(fp)) for fp in board.GetFootprints()]
    result=[]
    for i,(a,pa) in enumerate(items):
        for b,pb in items[i+1:]:
            if a.IsFlipped()==b.IsFlipped() and pa.intersection(pb).area>1e-5:
                result.append([a.GetReference(),b.GetReference()])
    return result

def fill(board):
    pcb.ZONE_FILLER(board).Fill(board.Zones())

# Board outline corners, named in board coordinates (KiCad y down: top is the smaller y).
CORNERS = ('top_left', 'top_right', 'bottom_left', 'bottom_right')

def corner_radii(config):
    """Outline corner radii (mm) from the board config's corner_radius_mm: a number for all four corners or a dict by
    corner name. Missing corners are square (0). Rounded corners are for handling (no sharp corner against hands or
    cable insulation) and the fit inside a rounded body; each corner is limited by the pads, copper and courtyards near it."""
    r = config.get('corner_radius_mm', 0)
    if not isinstance(r, dict): r = {k: r for k in CORNERS}
    if set(r) - set(CORNERS): raise ValueError(f'unknown corner names {sorted(set(r) - set(CORNERS))}')
    return {k: float(r.get(k, 0)) for k in CORNERS}

def rect_outline(config):
    """(x0, y0, x1, y1) of a rectangular outline: outline_mm if it is an axis-aligned rectangle, else size_mm from 0, 0.
    None for any other outline_mm polygon."""
    pts = config.get('outline_mm')
    if pts is None:
        w, h = config['size_mm']; return (0, 0, w, h)
    xs, ys = sorted({p[0] for p in pts}), sorted({p[1] for p in pts})
    return (xs[0], ys[0], xs[1], ys[1]) if len(pts) == 4 and len(xs) == 2 and len(ys) == 2 else None

def rounded_outline(board, rect, radii, width=.05):
    """Draw rect (x0, y0, x1, y1) on Edge.Cuts with a tangent arc of radii[corner] mm at each corner (0: square)."""
    x0, y0, x1, y1 = rect
    if any(v < 0 for v in radii.values()) or radii['top_left'] + radii['top_right'] > x1 - x0 \
            or radii['bottom_left'] + radii['bottom_right'] > x1 - x0 or radii['top_left'] + radii['bottom_left'] > y1 - y0 \
            or radii['top_right'] + radii['bottom_right'] > y1 - y0:
        raise ValueError(f'corner radii do not fit the outline: {radii}')
    def add(kind, *pts):
        s = pcb.PCB_SHAPE(board); s.SetShape(kind); s.SetLayer(pcb.Edge_Cuts); s.SetWidth(nm(width))
        if kind == pcb.SHAPE_T_ARC: s.SetArcGeometry(*(vec(*p) for p in pts))
        else: s.SetStart(vec(*pts[0])); s.SetEnd(vec(*pts[1]))
        board.Add(s); return s
    # Clockwise on screen: each corner is entered on one edge and left on the next.
    ends = []
    for name, (cx, cy), (sx, sy), vertical_first in (('top_left', (x0, y0), (1, 1), True), ('top_right', (x1, y0), (-1, 1), False),
                                                     ('bottom_right', (x1, y1), (-1, -1), True), ('bottom_left', (x0, y1), (1, -1), False)):
        r = radii[name]; on_v, on_h = (cx, cy + sy * r), (cx + sx * r, cy)
        a, b = (on_v, on_h) if vertical_first else (on_h, on_v)
        if r > 0:
            k = r / 2 ** .5
            add(pcb.SHAPE_T_ARC, a, (cx + sx * (r - k), cy + sy * (r - k)), b)
        ends.append((a, b))
    shapes = []
    for i, (_, leave) in enumerate(ends):
        enter = ends[(i + 1) % 4][0]
        if leave != enter: shapes.append(add(pcb.SHAPE_T_SEGMENT, leave, enter))
    return shapes

def render(c):
    for side,layers in [('top','F.Cu,F.Silkscreen,Edge.Cuts'),('bottom','B.Cu,B.Silkscreen,Edge.Cuts'),('assembly','F.Fab,F.CrtYd,Edge.Cuts')]:
        target=output(c.out/f'{side}.svg')
        run(['kicad-cli','pcb','export','svg','--layers',layers,'--mode-single','--page-size-mode','2','--exclude-drawing-sheet','-o',target,c.pcb])
        import cairosvg
        cairosvg.svg2png(url=str(target),write_to=str(output(c.out/f'{side}.png')),output_width=1400)

def load_arg(description):
    import argparse
    p=argparse.ArgumentParser(description=description); p.add_argument('board',type=Path)
    return p
