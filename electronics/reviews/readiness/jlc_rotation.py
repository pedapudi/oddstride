#!/usr/bin/env python3
"""CPL rotation and origin for every JLC-placed part, from JLC's own footprints.

JLC places each part by the EasyEDA footprint of its LCSC number, not by the KiCad
footprint. The rotation the CPL needs is the turn that carries the KiCad pads onto
JLC's pads, and the position is where JLC's footprint origin lands. This script
pairs the two pad sets with the open-source `jlcfootprint` resolver from
Bouni/kicad-jlcpcb-tools (downloaded separately; pass its parent folder) and
reports, per populated part: the rotation offset fab.py adds to KiCad's rotation
(write_offsets.py turns this table into each board's rotation_offsets.csv), the fit grade
(count/pitch/mirror mismatches mean the LCSC part does not fit the footprint),
and where JLC's package origin sits in the KiCad footprint frame (fab.py shifts Mid X/Y by it).

conf is the resolver's confidence in the pad fit. Where JLC's pads also fit the part turned (two identical
pads, a square pad grid), the fit says nothing about orientation and conf says so; check_orientation.py
then proves the orientation from the body outline, pin labels or the + mark (2026-12-09: the pad fit rated
the breakout6 fuse clips "high" while one clip of each pair was turned).

Run: tools/.venv/bin/python -I reviews/readiness/jlc_rotation.py <vendor dir> <cache.json> [board ...]
  The cache is kept in reviews/readiness/data/easyeda-cache.json; missing entries are fetched into it.
Writes reviews/readiness/data/jlc-rotation.csv.
"""
import csv, json, math, sys, time
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import pcbnew  # noqa: E402
from jlcfootprint.easyeda_client import EasyEdaClient  # noqa: E402
from jlcfootprint import easyeda_parse as ep  # noqa: E402
from jlcfootprint.geometry import Pad  # noqa: E402
from jlcfootprint.resolving import resolve_record  # noqa: E402
from jlcfootprint.geometry import easyeda_pads_to_mm  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from orient import symmetries  # noqa: E402

E = Path(__file__).resolve().parents[2]
BOARDS = {'pdn': E/'pdn', 'pdn2': E/'pdn2', 'logic': E/'logic', 'breakout6': E/'pdn'/'breakout6'}
cache_path = Path(sys.argv[2])
cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
client = EasyEdaClient()

boards = {}
codes = set()
for name in sys.argv[3:] or BOARDS:
    src = BOARDS[name]
    parts = {r['ref']: r for r in csv.DictReader(open(src/'parts.csv'))}
    pins = {(r['ref'], r['pad']): r['pin_name'] for r in csv.DictReader(open(src/'netlist.csv'))}
    boards[name] = (parts, pins, pcbnew.LoadBoard(str(E/'tools'/'out'/name/f'{name}.kicad_pcb')))
    codes |= {p['lcsc'] for p in parts.values() if p['populate'] == '1' and p['lcsc'].startswith('C')}

# Fetch: batch lookup, then each footprint and symbol document (cached as raw JSON bodies).
todo = sorted(c for c in codes if c not in cache)
for i in range(0, len(todo), 100):
    chunk = todo[i:i+100]
    body = client._request(ep_url := 'https://pro.easyeda.com/api/devices/searchByCodes',
                           {'codes': chunk, 'path': '0819f05c4eef4c71ace90d822a990e87'})
    res = ep.parse_devices_response(body, chunk)
    for c in chunk:
        h = res.hits.get(c)
        cache[c] = {'hit': None if h is None else dict(h.__dict__)}
for c in sorted(codes):
    h = cache[c].get('hit')
    if not h: continue
    for kind, uuid in (('fp', h['puuid']), ('sym', h['symbol_uuid'])):
        if uuid and kind not in cache[c]:
            try: cache[c][kind] = client._request(f'https://pro.easyeda.com/api/components/{uuid}')
            except Exception as e: cache[c][kind] = {'error': str(e)}
            time.sleep(0.5)
    cache_path.write_text(json.dumps(cache))

def record(c):
    h = cache[c].get('hit')
    if not h: return None
    hit = ep.DeviceHit(**h)
    fp = ep.parse_puuid_response(cache[c].get('fp'), hit.puuid)
    sym = ep.parse_symbol_response(cache[c]['sym'], hit.symbol_uuid) if cache[c].get('sym') else None
    return ep.assemble_record(c, hit, fp, sym)

mm = pcbnew.ToMM
rows = []
for name, (parts, pins, b) in boards.items():
    for fp in b.GetFootprints():
        ref = fp.GetReference(); p = parts[ref]
        if p['populate'] != '1': continue
        pads = []
        for q in fp.Pads():
            if not q.GetNumber(): continue
            rp = q.GetFPRelativePosition()
            pads.append(Pad(q.GetNumber(), mm(rp.x), mm(rp.y), mm(q.GetSize().x), mm(q.GetSize().y),
                            q.GetFPRelativeOrientation().AsDegrees(), pins.get((ref, q.GetNumber()), ''),
                            {pcbnew.PAD_SHAPE_RECT: 'rect', pcbnew.PAD_SHAPE_CIRCLE: 'circle',
                             pcbnew.PAD_SHAPE_OVAL: 'oval', pcbnew.PAD_SHAPE_ROUNDRECT: 'roundrect',
                             pcbnew.PAD_SHAPE_CUSTOM: 'custom'}.get(q.GetShape(), '')))
        rec = record(p['lcsc'])
        kicad_rot = fp.GetOrientationDegrees() % 360
        if rec is None:
            rows.append(dict(board=name, ref=ref, lcsc=p['lcsc'], fpid=str(fp.GetFPID().GetLibItemName()),
                             jlc_package='', status='no EasyEDA record', fit='', offset='', conf='',
                             kicad_rot=f'{kicad_rot:.0f}', cpl_rot_needed='', origin_dx='', origin_dy='', notes=''))
            continue
        v = resolve_record(pads, str(fp.GetFPID().GetLibItemName()), rec)
        o = v.origin
        # The resolver's confidence is in the pad fit. Where JLC's pads also fit turned, the fit cannot show the
        # orientation; say so, and leave the proof to check_orientation.py (body, labels or + mark).
        turns = sorted(symmetries([dict(u=q.x, v=-q.y, w=q.width, h=q.height, rot=q.rotation, shape=q.shape)
                                   for q in easyeda_pads_to_mm(rec.pads)])[0])
        conf = v.confidence if not turns else f"{v.confidence} fit; pads also fit turned {'/'.join(map(str, turns))}: orientation in orientation.csv"
        rows.append(dict(board=name, ref=ref, lcsc=p['lcsc'], fpid=str(fp.GetFPID().GetLibItemName()),
                         jlc_package=rec.package_name, status=v.status, fit=v.fit,
                         offset='' if v.rotation is None else v.rotation % 360, conf=conf,
                         kicad_rot=f'{kicad_rot:.0f}',
                         cpl_rot_needed='' if v.rotation is None else f'{(kicad_rot + v.rotation) % 360:.0f}',
                         origin_dx='' if o is None else f'{o[0]:.2f}', origin_dy='' if o is None else f'{o[1]:.2f}',
                         notes=v.note_text))
out = Path(__file__).resolve().parent/'data'/'jlc-rotation.csv'
if out.exists() and set(boards) != set(BOARDS):
    with out.open(newline='') as f:
        rows.extend(row for row in csv.DictReader(f) if row['board'] not in boards)
    order = {board: index for index, board in enumerate(BOARDS)}
    rows.sort(key=lambda row: order[row['board']])
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
print(out, len(rows))
