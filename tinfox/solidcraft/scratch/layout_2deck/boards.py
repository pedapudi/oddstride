"""Board facts from the board files (electronics/tools/out/<board>/<board>.kicad_pcb, parts.csv). Read only.
Per footprint: ref, footprint, side, centre and courtyard box in board-local mm (origin at the board's min corner,
x along KiCad x, y = KiCad -y so the frame is right-handed with z out of the component side), and height above the
board from a package table (datasheet/catalogue package heights; footprint 'descr' where it states one).
User items (D40: fuses, user plugs, switches, plug-in modules) get a mating axis: 'n' (normal to the board) or an
in-plane direction from the footprint 'Mating face toward' note / right-angle rule. -> boards.json"""
import re, json, math, csv
from pathlib import Path
E = Path('/home/sunil/git/oddstride/electronics')
OUT = Path(__file__).resolve().parent
BOARDS = {'pdn': 'pdn', 'logic': 'logic', 'pdn2': 'pdn2', 'breakout6': 'pdn/breakout6', 'usbpd': 'usbpd'}
# package heights above the board, mm (catalogue/JEDEC nominal maxima)
H = [(r'R_0603|C_0603|LED_0603', .9), (r'R_0805|LED_0805', .7), (r'C_0805', 1.35), (r'R_1206', .7), (r'C_1206', 1.8),
     (r'C_1210', 2.7), (r'C_1812|Fuse_1812', 2.0), (r'R_2512|SHUNT|Kelvin', .9), (r'SOT-23|SOT-353|SOT-363|TSOT', 1.2),
     (r'SOT-223', 1.8), (r'SOD-123', 1.35), (r'SOD-323', 1.1), (r'D_SMA', 2.4), (r'D_SMC', 2.6), (r'SOIC|QSOP', 1.75),
     (r'TSSOP|VSSOP|MSOP|TLV1702', 1.2), (r'QFN|WSON|RNN|RGY|RGE|RPW|RVC|DFN', 1.0), (r'HSOF', 2.4), (r'TDSON', 1.2),
     (r'TO-263', 4.8), (r'CP_Radial_D6.3', 11.5), (r'CP_Radial_D8', 11.5), (r'CP_Radial_D12.5', 20.5), (r'CP_D8_H9', 9.5),
     (r'CP_D12.5_H16.5', 17.0), (r'SRP1265|TMPC1265', 6.7), (r'SER2918H', 18.4), (r'CDRH105', 5.4), (r'CSBX2212', 12.5),
     (r'ACT1210', 2.6), (r'Crystal', .9), (r'TJ-S1615|LED_1615|WS2812', .8), (r'PogoPin', 12.5), (r'TestPoint|MountingHole|WireTap', 0.),
     (r'FUSE_ATO_BODY', 19.0), (r'FUSE_CLIP', 9.0), (r'XT60PW', 8.4), (r'XT30PW-2P2', 5.2), (r'XT30PW-F', 5.2),
     (r'USB_C', 3.3), (r'JST_GH', 4.25), (r'Mini-Fit', 13.0), (r'KF128', 10.0), (r'KF950', 13.5), (r'LINK_M5', 19.0),
     (r'SK12D07', 6.5), (r'SW_Push', 1.5), (r'PinHeader_2x03', 8.5), (r'FanPinHeader', 8.5), (r'XIAO_Socket_2x7', 12.0),
     (r'XIAO_Socket_Row', 8.5), (r'PAC05', 7.5), (r'MPQ0125|URF48', 14.4), (r'Fuse_Littelfuse|FUSE_45', 3.2)]
def height(fp):
    for pat, h in H:
        if re.search(pat, fp): return h
    return 2.0
def blocks(text, head):
    """Yield top-level '(head ...' s-expression blocks."""
    i = 0
    while True:
        j = text.find('(' + head + ' ', i)
        if j < 0: return
        d = 0
        for k in range(j, len(text)):
            c = text[k]
            if c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
        yield text[j:k + 1]; i = k + 1
num = r'(-?[\d.]+)'
def rot(x, y, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return x * c + y * s, -x * s + y * c   # KiCad: y down, cw-positive
out = {}
for b, pdir in BOARDS.items():
    t = (E / 'tools/out' / b / f'{b}.kicad_pcb').read_text()
    edge = [tuple(map(float, m)) for m in re.findall(r'\(gr_(?:line|rect)[^()]*?\(start ' + num + ' ' + num + r'\)\s*\(end ' + num + ' ' + num, t)]
    xs = [v for e in edge for v in (e[0], e[2])]; ys = [v for e in edge for v in (e[1], e[3])]
    gx0, gy1 = min(xs), max(ys)
    W, Hh = max(xs) - min(xs), max(ys) - min(ys)
    parts = {r['ref']: r for r in csv.DictReader(open(E / pdir / 'parts.csv'))}
    fps = []
    for blk in blocks(t, 'footprint'):
        name = re.match(r'\(footprint "([^"]+)"', blk).group(1)
        layer = re.search(r'\(layer "([FB])\.Cu"\)', blk).group(1)
        at = re.search(r'\(at ' + num + ' ' + num + r'(?: ' + num + r')?\)', blk); x, y, a = float(at.group(1)), float(at.group(2)), float(at.group(3) or 0)
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        descr = (re.search(r'\(descr "([^"]*)"', blk) or [None, ''])[1]
        pts = []
        for item in re.findall(r'\(fp_(?:line|rect|poly|circle)\s.*?\(layer "[FB]\.CrtYd"\)', blk, re.S):
            pts += [tuple(map(float, p)) for p in re.findall(r'\((?:start|end|xy|center) ' + num + ' ' + num + r'\)', item)]
        if not pts:
            for item in re.findall(r'\(pad .*?\)\s*\)', blk, re.S):
                m = re.search(r'\(at ' + num + ' ' + num, item); s = re.search(r'\(size ' + num + ' ' + num, item)
                if m and s: pts += [(float(m.group(1)) - float(s.group(1)) / 2, float(m.group(2)) - float(s.group(2)) / 2),
                                    (float(m.group(1)) + float(s.group(1)) / 2, float(m.group(2)) + float(s.group(2)) / 2)]
        if not pts: pts = [(-.5, -.5), (.5, .5)]
        gp = [rot(px, py, a) for px, py in pts]
        if layer == 'B': pass   # coordinates are already mirrored in the board file for back parts
        bx = [x + p[0] - gx0 for p in gp]; by = [gy1 - (y + p[1]) for p in gp]
        mate = None
        m = re.search(r'Mating face toward ([+-])y', descr)
        if m:
            d = (0., 1.) if m.group(1) == '-' else (0., -1.)   # local -y (KiCad, y down) is board-up in our frame
            dx, dy = rot(d[0], -d[1], a); mate = [round(dx, 3), round(-dy, 3)]
        fps.append(dict(ref=ref, fp=name, side='top' if layer == 'F' else 'bottom', c=[round(x - gx0, 2), round(gy1 - y, 2)],
                        rot=a, box=[round(min(bx), 2), round(min(by), 2), round(max(bx), 2), round(max(by), 2)],
                        h=height(name), mate_hint=mate, value=parts.get(ref, {}).get('value', ''), populate=parts.get(ref, {}).get('populate', '')))
    holes = [f['c'] for f in fps if f['fp'].startswith('MountingHole')]
    out[b] = dict(size=[round(W, 2), round(Hh, 2)], holes=holes, parts=fps)
    print(b, 'size', round(W, 1), round(Hh, 1), 'parts', len(fps), 'holes', holes, 'max h top', max(f['h'] for f in fps if f['side'] == 'top'),
          'max h bottom', max([f['h'] for f in fps if f['side'] == 'bottom'] or [0]))
(OUT / 'boards.json').write_text(json.dumps(out, indent=0))
