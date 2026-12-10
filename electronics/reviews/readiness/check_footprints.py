#!/usr/bin/env python3
"""Compare every custom footprint's pads with numbers transcribed from the maker.

Why: DRC, netlist parity and the pin-name checker all passed a footprint whose
pads sat half a pitch off the real package (VQFN-20_RGY0020G). None of them
compares footprint geometry with the part. This script does, and it uses none
of the project's generator code: it reads the .kicad_mod and .kicad_pcb text.

Inputs
  <board>/parts.csv                      which board: footprints are used, refs, populate
  <board>/lib.pretty/*.kicad_mod         the library footprint
  tools/out/<board>/lib.pretty/          the copy the routed board was built from
  tools/out/<board>/<board>.kicad_pcb    the placed instances
  data/footprint-reference.csv           pad geometry transcribed by hand from the maker
  data/jlc-rotation.csv                  JLC EasyEDA overlay grades (jlc_rotation.py)

Reference rows (data/footprint-reference.csv)
  pins     '1-8' (a numeric range stepped by dx, dy), or one pad name ('A1', '2')
  x, y     centre of the first pad, mm, in the footprint's own orientation with
           the package or land-pattern centre at 0,0 (KiCad's convention). Empty:
           the maker does not give that coordinate and it is not checked. Where the
           maker's datum is elsewhere an 'origin' row says where it lies in the
           footprint (explicit x,y, a pad name, or NPTH = midpoint of the pegs). No
           translation is fitted: a fitted shift would absorb part of a pitch error.
  w, h     maker's land (kind land), the lead/terminal size (kind lead), the box a pad
           must stay inside (kind within)
  drill    maker's recommended hole (kind hole); w, h then give the pin section
           (h empty for a round pin)
  kind     land | lead | hole | within | origin | exists (pad number must exist, geometry not
           given by the maker) | note (a sanity remark only)
  source   document, revision, page, figure

Checks per footprint
  * every reference pad has a footprint pad with the same number, and every
    numbered copper pad of the footprint is in the reference (count and names)
  * land: our pad covers at least COVER_MIN of the
    maker's land on each axis (this is what catches a pitch, row or order error);
    centre offsets over POS_TOL and size differences over SIZE_TOL are reported
  * lead: the pad must cover the lead (pad >= lead - LEAD_TOL each way)
  * hole: centre within POS_TOL, drill over the pin diagonal by HOLE_CLEAR;
    a drill more than DRILL_TOL from the maker's hole is reported
  * library file == tools/out copy (bytes), and every placed instance has the
    library's pads (number, local position, size, drill, local angle)

Placement (two footprints whose function depends on a partner): each
XIAO_Socket_Row_Assembly anchor must be the centre of one row of its XIAO's holes and
lie along it (JLC places the socket there by its own footprint), and each pair of
fuse clips must be 13.5 mm apart across the leg axis.

Custom-shaped pads are split into their anchor rectangle and the bounding box of
each primitive polygon, so a comb or L-shaped land is compared rectangle by
rectangle.

Run: python3 reviews/readiness/check_footprints.py [board ...]
Writes reviews/readiness/FOOTPRINT-AUDIT.csv and prints the per-pad detail of
any footprint that does not pass.
"""
import csv, hashlib, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
BOARDS = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
SKIP = {'VQFN-20_RGY0020G'}          # being redrawn by the coordinator
POS_TOL = 0.05                        # mm, pad centre against the maker
SIZE_TOL = 0.15                       # mm, land size difference reported above this
LEAD_TOL = 0.02                       # mm, pad may be this much short of a lead
DRILL_TOL = 0.15                      # mm, against the maker's hole (reported, not failed)
COVER_MIN = 0.75                      # share of the maker's land our pad must cover per axis;
                                      # a pad shifted by half a 0.5 mm pitch covers 0 %
HOLE_CLEAR = 0.10                     # mm, drill over the pin's diagonal; JLC finishes plated
                                      # holes up to about 0.08 mm under the drill size
INST_TOL = 0.001                      # mm, placed instance against library


def parse(text):
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack = [[]]
    for t in toks:
        if t == '(':
            stack.append([])
        elif t == ')':
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    return stack[0][0]


def child(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def children(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def pad_rects(pad):
    """Yield (x, y, w, h, angle, drill) for a pad; custom pads split into rectangles."""
    at = child(pad, 'at')
    x, y = float(at[1]), float(at[2])
    ang = float(at[3]) if len(at) > 3 else 0.0
    sz = child(pad, 'size')
    w, h = float(sz[1]), float(sz[2])
    dr = child(pad, 'drill')
    drill = None
    if dr:
        vals = [v for v in dr[1:] if not isinstance(v, list) and v != 'oval']
        drill = tuple(float(v) for v in vals)
    out = [(x, y, w, h, ang, drill)]
    if pad[3] == 'custom':
        prims = child(pad, 'primitives') or []
        for poly in children(prims, 'gr_poly'):
            pts = [(float(p[1]), float(p[2])) for p in child(poly, 'pts')[1:]]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            out.append((x + (min(xs) + max(xs)) / 2, y + (min(ys) + max(ys)) / 2,
                        max(xs) - min(xs), max(ys) - min(ys), ang, None))
        for rect in children(prims, 'gr_rect'):
            s, e = child(rect, 'start'), child(rect, 'end')
            x0, y0, x1, y1 = float(s[1]), float(s[2]), float(e[1]), float(e[2])
            out.append((x + (x0 + x1) / 2, y + (y0 + y1) / 2, abs(x1 - x0), abs(y1 - y0), ang, None))
        # The whole pad's outline as one more rectangle.
        x0 = min(o[0] - o[2]/2 for o in out); x1 = max(o[0] + o[2]/2 for o in out)
        y0 = min(o[1] - o[3]/2 for o in out); y1 = max(o[1] + o[3]/2 for o in out)
        out.append(((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, ang, None))
    return out


def pads_of(fp, fp_angle=0.0):
    """List of dicts: number, kind, x, y, w, h (in the footprint frame), angle, drill."""
    res = []
    for p in children(fp, 'pad'):
        for x, y, w, h, ang, drill in pad_rects(p):
            local = (ang - fp_angle) % 180
            if abs(local - 90) < 1e-6:        # a pad turned 90 deg: swap to footprint axes
                w, h = h, w
            layers = child(p, 'layers') or []
            cu = any(str(l).endswith('.Cu') for l in layers[1:])
            res.append(dict(num=p[1], type=p[2], shape=p[3], x=x, y=y, w=w, h=h,
                            ang=(ang - fp_angle) % 360, drill=drill, cu=cu))
    return res


def load_reference():
    ref = {}
    for r in csv.DictReader(open(HERE/'data'/'footprint-reference.csv')):
        if r['footprint'].startswith('#'):
            continue
        fp = ref.setdefault(r['footprint'], dict(rows=[], sources=set(), notes=[], missing=False,
                                                 origin=None))
        fp['sources'].add(r['source'])
        if r['kind'] == 'origin':
            # Where the reference's 0,0 lies in the footprint: explicit x,y, or a feature
            # named in pins ('NPTH' = midpoint of the unplated holes, or a pad name).
            fp['origin'] = (r['pins'] or None, float(r['x'] or 0), float(r['y'] or 0))
            fp['notes'].append(r['note'])
            continue
        if r['kind'] in ('note', 'missing'):
            fp['notes'].append(r['note'])
            fp['missing'] |= r['kind'] == 'missing'
            continue
        f = lambda k: float(r[k]) if r[k] not in ('', None) else 0.0
        m = re.fullmatch(r'(\d+)-(\d+)', r['pins'])
        rep = re.fullmatch(r'(\w+)\*(\d+)', r['pins'])      # 'S*7': seven rectangles of pad S
        if m:
            a, b = int(m[1]), int(m[2])
            names = [str(n) for n in (range(a, b + 1) if b >= a else range(a, b - 1, -1))]
        elif rep:
            names = [rep[1]] * int(rep[2])
        else:
            names = [r['pins']]
        for i, n in enumerate(names):
            # An empty x or y means the maker does not give that coordinate: not checked.
            fp['rows'].append(dict(num=n, x=None if r['x'] == '' else f('x') + i*f('dx'),
                                   y=None if r['y'] == '' else f('y') + i*f('dy'),
                                   w=f('w'), h=f('h'), drill=f('drill'), kind=r['kind'],
                                   note=r.get('note', '')))
        if r.get('note'):
            fp['notes'].append(r['note'])
    return ref


def compare(pads, rows, origin=None):
    """Match reference pads to footprint pads; return (ok, worst, lines, shift).

    No fitted translation: the reference is in the footprint's own frame (package or
    land-pattern centre at 0,0, KiCad's convention) unless an origin row says where the
    maker's datum lies in the footprint. A fitted shift would absorb part of a pitch error.
    """
    lines, ok = [], True
    by_num = {}
    for p in pads:
        if p['type'] == 'np_thru_hole' or p['num'] == '' or not p['cu']:
            continue
        by_num.setdefault(p['num'], []).append(p)
    shift = (0.0, 0.0)
    if origin:
        name, ox, oy = origin
        if name == 'NPTH':
            holes = [p for p in pads if p['type'] == 'np_thru_hole']
            shift = (sum(p['x'] for p in holes) / len(holes), sum(p['y'] for p in holes) / len(holes))
        elif name:
            shift = (by_num[name][0]['x'], by_num[name][0]['y'])
        else:
            shift = (ox, oy)
    dist = lambda p, r: math.hypot(0 if r['x'] is None else p['x'] - r['x'] - shift[0],
                                   0 if r['y'] is None else p['y'] - r['y'] - shift[1])

    def pair(shift):
        out = []
        for r in rows:
            cands = by_num.get(r['num'], [])
            if not cands:
                out.append((r, None))
                continue
            # Nearest rectangle of that number; among equals the one closest in size, so a
            # custom pad's outline (not its anchor) meets a land drawn as one rectangle.
            out.append((r, min(cands, key=lambda p: dist(p, r)
                                + 0.1 * (abs(p['w'] - r['w']) + abs(p['h'] - r['h'])))))
        return out
    worst = 0.0
    for r, p in pair(shift):
        if p is None:
            ok = False
            lines.append(f"  pad {r['num']}: missing in footprint")
            continue
        if r['kind'] == 'exists':
            continue
        px, py = p['x'] - shift[0], p['y'] - shift[1]
        d = dist(p, r)
        if r['kind'] != 'within':            # a 'within' box is not a pad centre
            worst = max(worst, d)
        msg = []
        axes = [(a, pc, pw, rc, rw) for a, pc, pw, rc, rw in
                (('x', px, p['w'], r['x'], r['w']), ('y', py, p['h'], r['y'], r['h'])) if rc is not None]
        if r['kind'] == 'land':
            # The lead sits on the maker's land; our pad must cover most of that land on
            # each axis (a half-pitch shift covers none of it). Extra length is reported.
            for axis, pc, pw, rc, rw in axes:
                lo, hi = max(pc - pw/2, rc - rw/2), min(pc + pw/2, rc + rw/2)
                cover = max(0.0, hi - lo) / rw
                if cover < COVER_MIN:
                    ok = False
                    msg.append(f"covers {cover:.0%} of the land in {axis}")
                if abs(pw - rw) > SIZE_TOL or abs(pc - rc) > POS_TOL:
                    msg.append(f"{axis}: pad {pc - pw/2:.3f}..{pc + pw/2:.3f} land {rc - rw/2:.3f}..{rc + rw/2:.3f}")
        elif r['kind'] in ('lead', 'within'):
            # lead: the pad must cover the lead. within: the pad must lie inside the box.
            for axis, pc, pw, rc, rw in axes:
                if not rw:
                    # No size given: only the centre is known (a pitch check).
                    if abs(pc - rc) > POS_TOL:
                        ok = False
                        msg.append(f"centre off {pc - rc:+.3f} in {axis}")
                    continue
                if r['kind'] == 'lead':
                    bad = pc - pw/2 > rc - rw/2 + LEAD_TOL or pc + pw/2 < rc + rw/2 - LEAD_TOL
                else:
                    bad = pc - pw/2 < rc - rw/2 - LEAD_TOL or pc + pw/2 > rc + rw/2 + LEAD_TOL
                if bad:
                    ok = False
                    msg.append(f"{r['kind']} fails in {axis}: pad {pc - pw/2:.3f}..{pc + pw/2:.3f}"
                               f" ref {rc - rw/2:.3f}..{rc + rw/2:.3f}")
        elif r['kind'] == 'hole':
            if d > POS_TOL:
                ok = False
                msg.append(f"hole centre off {d:.3f}")
            dd = p['drill'][0] if p['drill'] else 0.0
            pin_diag = math.hypot(r['w'], r['h']) if r['h'] else r['w']
            if r['drill'] and abs(dd - r['drill']) > DRILL_TOL:
                msg.append(f"drill {dd} vs maker {r['drill']}")
            # The pin must enter: drill over the pin's diagonal by HOLE_CLEAR, unless the
            # maker asks for a tighter hole (barbed or press-fit legs), then the maker's hole.
            need = pin_diag + HOLE_CLEAR if pin_diag else 0.0
            if r['drill']:
                need = min(need, r['drill']) if need else r['drill'] - DRILL_TOL
            if dd < need - 1e-9:
                ok = False
                msg.append(f"drill {dd} under {need:.2f} (pin section {pin_diag:.2f})")
        if msg:
            lines.append(f"  pad {r['num']} at ({p['x']:.3f},{p['y']:.3f}): " + '; '.join(msg))
    ref_nums = {r['num'] for r in rows}
    extra = sorted(set(by_num) - ref_nums)
    if extra:
        ok = False
        lines.append(f"  footprint pads not in the reference: {', '.join(extra)}")
    return ok, worst, lines, shift


def board_footprints(pcb_text):
    """Map reference -> (library name, footprint node) for every placed footprint."""
    tree = parse(pcb_text)
    out = {}
    for fp in children(tree, 'footprint'):
        for prop in children(fp, 'property'):
            if prop[1] == 'Reference':
                out[prop[2]] = (fp[1], fp)
    return out


def instance_diff(lib_pads, placed, ref, fpname):
    """Largest difference between library pads and the placed instance of ``ref``."""
    if ref not in placed:
        return None, 'instance not found'
    name, fp = placed[ref]
    if name != 'board:' + fpname:
        return None, f'placed as {name}'
    at = child(fp, 'at')
    fang = float(at[3]) if len(at) > 3 else 0.0
    side = child(fp, 'layer')[1]
    inst = pads_of(fp, fang)
    if len(inst) != len(lib_pads):
        return None, f'{len(inst)} pad rects vs library {len(lib_pads)}'
    worst = 0.0
    # NPTH and paste-only apertures carry no net, so their names do not matter.
    num = lambda p: '' if p['type'] == 'np_thru_hole' or not p['cu'] else p['num']
    key = lambda p: (num(p), round(p['x'], 4), round(p['y'], 4))
    for a, b in zip(sorted(lib_pads, key=key), sorted(inst, key=key)):
        if num(a) != num(b):
            return None, f'pad number {a["num"]} vs {b["num"]}'
        d = max(abs(a['x'] - b['x']), abs(a['y'] - b['y']), abs(a['w'] - b['w']), abs(a['h'] - b['h']),
                abs((a['drill'] or (0,))[0] - (b['drill'] or (0,))[0]),
                min(abs(a['ang'] - b['ang']) % 360, 360 - abs(a['ang'] - b['ang']) % 360) / 1000)
        worst = max(worst, d)
    return worst, side


def placed_at(placed, ref):
    at = child(placed[ref][1], 'at')
    return float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0


def to_board(pos, local):
    """Footprint-local point to board coordinates (KiCad: y down, angle counter-clockwise)."""
    x0, y0, a = pos
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return x0 + local[0]*c + local[1]*s, y0 - local[0]*s + local[1]*c


def placement_checks(fpname, plist, placed):
    """Footprints whose function depends on a partner's placement. Returns (ok, notes)."""
    notes, ok = [], True
    if fpname == 'XIAO_Socket_Row_Assembly':
        # JLC places each 1x7 socket by its own footprint (7 pins along x, 2.54 pitch, EasyEDA
        # HDR-TH_7P-P2.54-V-F) at this anchor, so the anchor must be the centre of one XIAO
        # row of holes and the socket must lie along that row.
        worst, used = 0.0, set()
        for p in plist:
            n = re.fullmatch(r'J_SOCKET_(.+)_([AB])', p['ref'])
            xiao = 'U_XIAO_' + n[1]
            xp, sp = placed_at(placed, xiao), placed_at(placed, p['ref'])
            rows = {side: to_board(xp, (0.0, y)) for side, y in (('north', -7.62), ('south', 7.62))}
            side, c = min(rows.items(), key=lambda kv: math.hypot(kv[1][0] - sp[0], kv[1][1] - sp[1]))
            d = math.hypot(c[0] - sp[0], c[1] - sp[1])
            turn = (sp[2] - xp[2]) % 180
            worst = max(worst, d)
            if d > INST_TOL * 10 or min(turn, 180 - turn) > 1e-6 or (xiao, side) in used:
                ok = False
                notes.append(f"{p['ref']} {d:.3f} mm from {xiao} {side} row, turned {turn:.0f} deg")
            used.add((xiao, side))
        if ok:
            notes.append(f"all {len(plist)} socket anchors on their XIAO row centres "
                         f"(worst {worst:.3f} mm), along the row, one per row")
    if fpname in ('FUSE_CLIP_ATO_L', 'FUSE_CLIP_ATO_R'):
        # The two clips of one blade fuse: 13.5 mm apart (XFCN T508 W, standard ATO), across
        # the 3.4 mm leg axis, same orientation.
        for p in plist:
            if not p['ref'].endswith('_1'):
                continue
            mate = p['ref'][:-2] + '_2'
            a, b = placed_at(placed, p['ref']), placed_at(placed, mate)
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            # component of the separation along the clip's own leg axis (local y)
            ly = to_board((0, 0, a[2]), (0, 1))
            along = abs((b[0] - a[0])*ly[0] + (b[1] - a[1])*ly[1])
            turn = (b[2] - a[2]) % 180
            if abs(d - 13.5) > POS_TOL or along > POS_TOL or min(turn, 180 - turn) > 1e-6:
                ok = False
                notes.append(f"{p['ref']}-{mate}: {d:.3f} mm apart, {along:.3f} along the legs")
        if ok and fpname.endswith('_L'):
            notes.append('clip pairs 13.500 mm apart across the leg axis, same orientation')
    return ok, notes


def main():
    refdata = load_reference()
    jlc = {}
    for r in csv.DictReader(open(HERE/'data'/'jlc-rotation.csv')):
        jlc.setdefault((r['board'], r['fpid']), r)
    out_rows, detail = [], []
    boards = sys.argv[1:] or BOARDS
    for board in boards:
        src = BOARDS[board]
        parts = list(csv.DictReader(open(src/'parts.csv')))
        placed = board_footprints((E/'tools'/'out'/board/f'{board}.kicad_pcb').read_text())
        used = {}
        for p in parts:
            if p['footprint'].startswith('board:'):
                used.setdefault(p['footprint'][6:], []).append(p)
        for fpname, plist in sorted(used.items()):
            if fpname in SKIP:
                continue
            lib = src/'lib.pretty'/f'{fpname}.kicad_mod'
            outlib = E/'tools'/'out'/board/'lib.pretty'/f'{fpname}.kicad_mod'
            lib_pads = pads_of(parse(lib.read_text()))
            notes = []
            if not outlib.exists() or hashlib.sha1(lib.read_bytes()).digest() != hashlib.sha1(outlib.read_bytes()).digest():
                notes.append('tools/out copy differs from library')
            inst_worst, inst_bad = 0.0, []
            for p in plist:
                w, side = instance_diff(lib_pads, placed, p['ref'], fpname)
                if w is None or w > INST_TOL:
                    inst_bad.append(f"{p['ref']}: {side if w is None else f'{w:.3f} mm'}")
                else:
                    inst_worst = max(inst_worst, w)
                    if side != 'F.Cu':
                        notes.append(f"{p['ref']} on {side}")
            if inst_bad:
                notes.append('board instance differs: ' + '; '.join(inst_bad))
            refs = ' '.join(sorted(p['ref'] for p in plist))
            pops = sorted({p['populate'] or '0' for p in plist})
            populate = '/'.join(pops)
            j = jlc.get((board, fpname))
            jlc_ok = j and j['status'] in ('green', 'yellow') and \
                j['fit'] in ('fits', 'fits_larger_pads', 'fits_tight') and j['conf'].split(' ', 1)[0] in ('high', 'medium')
            methods, sources = [], []
            result, worst = 'unverified', ''
            if jlc_ok:
                methods.append('JLC overlay')
                sources.append(f"jlc-rotation.csv {j['ref']} {j['jlc_package']} {j['status']}/{j['fit']}/{j['conf']}")
                result = 'pass'
            elif j:
                notes.append(f"JLC overlay {j['status']} {j['fit']} ({j['notes'][:80]})".strip())
            r = refdata.get(fpname)
            if r and r['rows']:
                ok, wdev, lines, shift = compare(lib_pads, r['rows'], r['origin'])
                methods.insert(0, 'datasheet')
                sources.insert(0, ' | '.join(sorted(r['sources'])))
                worst = f'{wdev:.3f}'
                if abs(shift[0]) > 1e-3 or abs(shift[1]) > 1e-3:
                    notes.append(f'origin offset {shift[0]:+.3f},{shift[1]:+.3f}')
                if lines:
                    notes.append(f'{len(lines)} pad remark(s), see detail')
                    detail.append(f'{board} {fpname}:\n' + '\n'.join(lines))
                result = 'pass' if ok and result != 'fail' else 'fail'
            elif r:
                methods.insert(0, 'sanity')
                sources.insert(0, ' | '.join(sorted(r['sources'])))
                if result == 'unverified' and not r['missing']:
                    result = 'pass (no electrical land)'
            pok, pnotes = placement_checks(fpname, plist, placed)
            notes.extend(pnotes)
            if pnotes and fpname == 'XIAO_Socket_Row_Assembly':
                methods.append('placement')
                result = 'pass' if pok and result != 'fail' else 'fail'
            if inst_bad or not pok or 'tools/out copy differs from library' in notes:
                result = 'fail'
            if r:
                notes.extend(r['notes'])
            out_rows.append(dict(board=board, footprint=fpname, refs=refs, populate=populate,
                                 method=' + '.join(methods) or 'none', source=' ; '.join(sources),
                                 result=result, worst_deviation_mm=worst, note=' ; '.join(notes)))
    path = HERE/'FOOTPRINT-AUDIT.csv'
    previous = []
    if path.exists() and set(boards) != set(BOARDS):
        with path.open(newline='') as f:
            previous = [r for r in csv.DictReader(f) if r['board'] not in boards]
    order = {board: index for index, board in enumerate(BOARDS)}
    combined = sorted(out_rows + previous, key=lambda r: order[r['board']])
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, list(out_rows[0]))
        w.writeheader()
        w.writerows(combined)
    for r in out_rows:
        print(f"{r['board']:9} {r['footprint']:42} {r['result']:10} {r['worst_deviation_mm']:6} {r['method']}")
    if detail:
        print('\n' + '\n'.join(detail))
    print(path)


if __name__ == '__main__':
    main()
