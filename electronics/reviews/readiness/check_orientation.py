#!/usr/bin/env python3
"""Does JLC's placement of each part prove its orientation, not only that its pads land?

Why this exists (2026-12-09, reviews/readiness/PREORDER-CHECK.md addendum): the pad tests passed six breakout6
fuse clips that JLC would have fitted backwards. A two-leg clip has two identical pads, so its pads land either
way round; what told the two placements apart was only the body outline, which no check judged. A test is
evidence only for what it can tell apart.

For every fitted part this script places JLC's own EasyEDA footprint at the CPL row fab.placements() writes
(the transform of check_cpl.py and check_cpl_cover.py) and asks two questions.

1. Does every JLC pad land on our copper of the same pin? (KiCad's pad hit test, then same_pin(): polarity
   terms must agree by function; other pins by pad number or the first letter of the function. A JLC pin
   labelled only by a number names no function and is judged by copper alone.)
2. Is there another turn of the part (90, 180 or 270 deg about the centre of its pads) that JLC's pads would
   accept just as well? For each such turn the placement is proven only by something that turn would change:
   - pin labels: two pads the turn swaps carry different functions in JLC's symbol (question 1 checks them);
   - body: JLC's package outline (EasyEDA layer 48) moves by d >= 0.3 mm under the turn, and its centre sits
     within d/3 of our F.Fab centre (beyond 2d/3 the part is turned; between, as for a round can whose JLC
     outline is drawn off-centre, the body decides nothing and the next test must);
   - "+" mark: JLC's footprint or symbol "+" names a pad the turn moves, and that pad lands on our +/anode pad;
   - or the turn changes nothing that matters: the pads it swaps carry the same function on our side, and the
     body does not move.
   Anything else is NOT SHOWN.

Parts without an EasyEDA record are judged on our own footprint: only a part whose pads, functions and F.Fab
outline are unchanged by every turn (a single round pad) needs no evidence. All other gaps need a recorded
check in data/orientation-manual.csv (board, ref, cpl_rot, evidence): a person looking at JLC's placement
preview or the maker's drawing, for that rotation. The F.Fab outline is our statement of the real part; where
it is wrong this test inherits the error (the old mirrored clip footprints were right, their CPL rows were not).

Writes data/orientation.csv: one row per fitted part with its CPL point and rotation; tools/fab.py refuses to
export order files unless every fitted part has a row there with the same LCSC number, point and rotation, and
a verdict of shown, irrelevant or manual. Any placement change therefore needs this script rerun.

usage (from electronics/): tools/.venv/bin/python -I reviews/readiness/check_orientation.py <vendor dir> <cache.json> [board ...]
  vendor dir and cache as jlc_rotation.py describes (jlc_rotation.py fetches missing cache entries).
JLC data: JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), through the jlcfootprint
resolver from Bouni/kicad-jlcpcb-tools.
"""
import csv, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; E = HERE.parents[1]
sys.path[:0] = [sys.argv[1], str(E / 'tools')]
from jlcfootprint import easyeda_parse as ep  # noqa: E402
from jlcfootprint.geometry import easyeda_pads_to_mm  # noqa: E402
from jlcfootprint.polarity import normalise_function  # noqa: E402
from jlcfootprint.drawing import drawing_marks  # noqa: E402
import fab  # noqa: E402
from common import Contract, pcb  # noqa: E402
sys.path.insert(0, str(HERE))
from orient import TOL, turn, symmetries  # noqa: E402

BOARDS = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
BODY_MOVE = 0.3   # mm: a body that moves less than this under a turn cannot tell the turn apart
OUT = HERE / 'data' / 'orientation.csv'
MANUAL = HERE / 'data' / 'orientation-manual.csv'
cache = json.loads(Path(sys.argv[2]).read_text())
boards = sys.argv[3:] or list(BOARDS)


def fn(text):
    """A pin function reduced to one letter: A for anode/+/positive, K for cathode/-/negative, else the first letter."""
    t = normalise_function(text or '')
    if t in ('+', 'ANODE', 'POS', 'POSITIVE'): return 'A'
    if t in ('-', 'CATHODE', 'KATHODE', 'NEG', 'NEGATIVE'): return 'K'
    return t[:1]


def same_pin(number, jlc, hit, ours):
    """A JLC pad lands on the right pin. Polarity terms (A/K, +/-) must agree by function: JLC's label says
    where the physical cathode or + goes. Otherwise the same pad number suffices (both footprints number
    pins from the maker's pin 1; names differ in wording: EP/PAD, OUT/VOUT), or the same first letter
    where our footprint merges pins under other numbers (the TOLL source comb)."""
    a, b = fn(jlc), fn(ours)
    if a == 'C' and b == 'K': a = 'K'                   # JLC labels a diode's cathode C
    if a in 'AK' and a and b in ('A', 'K'): return a == b
    return not a or number in hit or a == b


def body_centre(lcsc):
    """JLC package outline (EasyEDA layer 48) centre in the footprint frame, mm, Y up; None if not drawn."""
    shapes = [json.loads(l) for l in cache[lcsc]['fp']['result']['dataStr'].splitlines() if l.startswith('["POLY"')]
    shapes = [s[6] for s in shapes if s[4] == 48 and isinstance(s[6], list) and s[6] and not isinstance(s[6][0], str)]
    pts = [v for s in shapes for v in s if not isinstance(v, str)]
    if not pts: return None
    xs = [pts[i] * 0.0254 for i in range(0, len(pts), 2)]; ys = [pts[i] * 0.0254 for i in range(1, len(pts), 2)]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def fab_centre(fp):
    bb = [g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayerName() == 'F.Fab']
    if not bb: return None
    return (pcb.ToMM((min(q.GetLeft() for q in bb) + max(q.GetRight() for q in bb)) / 2),
            pcb.ToMM((min(q.GetTop() for q in bb) + max(q.GetBottom() for q in bb)) / 2))


def judge_jlc(ref, lcsc, fp, X, Y, rot, names):
    h = cache[lcsc]['hit']
    rec = ep.assemble_record(lcsc, ep.DeviceHit(**h), ep.parse_puuid_response(cache[lcsc]['fp'], h['puuid']),
                             ep.parse_symbol_response(cache[lcsc]['sym'], h['symbol_uuid']) if cache[lcsc].get('sym') else None)
    label = {q.number: q.label for q in rec.symbol_pins}
    a = math.radians(rot)
    place = lambda u, v: (X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a))
    pads, bad = [], []
    for p in easyeda_pads_to_mm(rec.pads):
        u, v = p.x, -p.y
        gx, gy = place(u, v)
        hit = [q.GetNumber() for q in fp.Pads() if q.GetNumber() and q.HitTest(pcb.VECTOR2I(pcb.FromMM(gx), pcb.FromMM(-gy)))]
        ours = names.get((ref, hit[0]), '') if hit else ''
        if not hit or not same_pin(p.number, label.get(p.number, ''), hit, ours):
            bad.append(f"JLC {p.number}({label.get(p.number, '')})->{'/'.join(hit) or 'none'}({ours})")
        pads.append(dict(n=p.number, u=u, v=v, w=p.width, h=p.height, rot=p.rotation, shape=p.shape,
                         jlc=label.get(p.number, ''), ours=ours))
    if bad: return 'PADS WRONG', '; '.join(bad)
    sym, (cu, cv) = symmetries(pads)
    if not sym: return 'shown', 'pads fit one way only'
    body = body_centre(lcsc); ours_c = fab_centre(fp)
    try:
        marks = drawing_marks(rec.symbol_shapes, rec.footprint_shapes, rec.footprint_origin)
        plus = marks.positive_pad or marks.positive_pin
    except Exception:
        plus = None
    why = []
    for deg, m in sorted(sym.items()):
        swaps = [(pads[i], pads[j]) for i, j in m.items() if i != j]
        if any(fn(p['jlc']) and fn(q['jlc']) and fn(p['jlc']) != fn(q['jlc']) for p, q in swaps):
            why.append(f'{deg}: pin labels'); continue
        if body:
            bu, bv = turn(*body, cu, cv, deg); d = math.hypot(bu - body[0], bv - body[1])
            if d >= BODY_MOVE and ours_c:
                gx, gy = place(*body); e = math.hypot(gx - ours_c[0], -gy - ours_c[1])
                if e < d / 3: why.append(f'{deg}: body {e:.2f} mm from ours (turned {d:.2f})'); continue
                if e > 2 * d / 3: return 'BODY TURNED', f'turn {deg}: JLC body {e:.2f} mm from our F.Fab, the turn moves it {d:.2f}'
                # our outline sits between the two: the body cannot decide (round can, offset outline); go on to the mark
        else: d = 0   # no outline drawn
        pp = next((p for p in pads if p['n'] == plus), None) if plus else None
        if pp and any(p is pp for p, q in swaps):
            if fn(pp['ours']) == 'A': why.append(f'{deg}: "+" on our + pad'); continue
            return 'MARK WRONG', f'JLC "+" pad {plus} lands on our pin {pp["ours"]!r}'
        if all(fn(p['ours']) == fn(q['ours']) for p, q in swaps) and (not body or d < BODY_MOVE):
            why.append(f'{deg}: no difference'); continue
        return 'NOT SHOWN', f'turn {deg} fits the pads and nothing checked tells it apart'
    return ('irrelevant' if all(w.endswith('no difference') for w in why) else 'shown'), '; '.join(why)


def judge_ours(ref, fp, names):
    pads = []
    for q in fp.Pads():
        rp = q.GetFPRelativePosition()
        pads.append(dict(n=q.GetNumber(), u=pcb.ToMM(rp.x), v=-pcb.ToMM(rp.y), w=pcb.ToMM(q.GetSize().x), h=pcb.ToMM(q.GetSize().y),
                         rot=q.GetFPRelativeOrientation().AsDegrees(), shape=q.GetShape(), ours=names.get((ref, q.GetNumber()), '')))
    sym, _ = symmetries(pads)
    if set(sym) == {90, 180, 270} and all(fn(pads[i]['ours']) == fn(pads[j]['ours']) for m in sym.values() for i, j in m.items()):
        c = fab_centre(fp); o = fp.GetPosition()
        if c is None or math.hypot(c[0] - pcb.ToMM(o.x), c[1] - pcb.ToMM(o.y)) < BODY_MOVE:
            return 'irrelevant', 'no EasyEDA record; our footprint is the same under every turn'
    return 'NOT SHOWN', 'no EasyEDA record and the part is not symmetric'


manual = {(r['board'], r['ref'], r['cpl_rot']): r['evidence'] for r in csv.DictReader(open(MANUAL))} if MANUAL.exists() else {}
old = [r for r in csv.DictReader(open(OUT))] if OUT.exists() else []
rows = [r for r in old if r['board'] not in boards]
for name in boards:
    c = Contract(BOARDS[name]); parts = {p['ref']: p for p in c.parts}
    b = pcb.LoadBoard(str(c.pcb))
    names = {(r['ref'], r['pad']): r['pin_name'] for r in csv.DictReader(open(BOARDS[name] / 'netlist.csv'))}
    for ref, xs, ys, side, rs in fab.placements(c, b)[0]:
        lcsc = parts[ref]['lcsc']; fp = b.FindFootprintByReference(ref)
        X, Y, rot = float(xs[:-2]), float(ys[:-2]), float(rs)
        if side != 'Top': verdict, ev = 'NOT SHOWN', 'bottom-side placement is not modelled here'
        elif cache.get(lcsc, {}).get('hit') and cache[lcsc].get('fp') and 'error' not in cache[lcsc]['fp']:
            verdict, ev = judge_jlc(ref, lcsc, fp, X, Y, rot, names)
        else: verdict, ev = judge_ours(ref, fp, names)
        if verdict not in ('shown', 'irrelevant') and (name, ref, rs) in manual:
            verdict, ev = 'manual', f'{verdict} ({ev}); judged: {manual[(name, ref, rs)]}'
        rows.append(dict(board=name, ref=ref, lcsc=lcsc, footprint=parts[ref]['footprint'], cpl_x=xs, cpl_y=ys, cpl_rot=rs,
                         verdict=verdict, evidence=ev))
rows.sort(key=lambda r: (r['board'], r['ref']))
with open(OUT, 'w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
from collections import Counter
for name in boards:
    n = Counter(r['verdict'] for r in rows if r['board'] == name)
    print(name, dict(n))
    for r in rows:
        if r['board'] == name and r['verdict'] not in ('shown', 'irrelevant', 'manual'):
            print(f"  {r['ref']} {r['lcsc']} rot {r['cpl_rot']}: {r['verdict']}: {r['evidence']}")
