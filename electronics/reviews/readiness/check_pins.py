#!/usr/bin/env python3
"""Pin-by-pin audit: netlist.csv x pins/<part>.csv x nets-<board>.csv -> PIN-AUDIT-<board>.csv.

The three inputs are plain tables a third party can re-check against the datasheets:

pins/<key>.csv, one per part type (key = parts.csv mpn, or value when mpn is empty,
with characters outside [A-Za-z0-9._-] replaced by '_'). Needed for every part with
3 or more distinct pads and every polarized 2-pad part (diode, LED, polarized cap).
  pin            datasheet pin number; must equal the footprint pad / netlist pad
  datasheet_name pin name as the datasheet prints it
  type           power_in | ground | input | output | bidir | open_drain | analog |
                 passive | nc | exposed_pad
  abs_max_v      datasheet absolute maximum, volts relative to the part's own ground;
  abs_min_v      or relative to another pin of the same part, written NAME+V / NAME-V
                 (e.g. SW+6), which this script reports for review instead of judging;
                 empty when the datasheet gives none
  required       ';'-separated: gnd | must not float | pull-up | pull-down | leave open |
                 tie to <net or pin name> | free text (reported for review)
  source         datasheet URL, revision, page and table/figure. A row the extractor
                 was unsure of starts with 'UNSURE:'.
pins/PROVENANCE.csv  key,produced_by,method,date,notes  (how each pins file was made)

nets-<board>.csv
  net,normal_min_v,normal_max_v,fault_min_v,fault_max_v,basis
  volts against the board's ground; ground nets are 0,0. fault_* are the extremes in the
  faults the design already analyses (surge clamp, battery range); empty = same as normal.
  basis names the rail and the decision or file row.

Checks per pin of every instance: pad set equals the pins file's pin set; netlist pin
name against datasheet name (reported, not judged); net range within abs limits;
required connections; floating inputs; two push-pull outputs on one net; exposed pads
connected. Results: PASS, FAIL, REVIEW (a person must judge), NOFILE.
Run: python3 check_pins.py <board>   (pdn, pdn2, logic, breakout6)
"""
import csv, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
SRC = {'pdn': 'pdn', 'pdn2': 'pdn2', 'logic': 'logic', 'breakout6': 'pdn/breakout6'}
board = sys.argv[1]
parts = {r['ref']: r for r in csv.DictReader(open(E/SRC[board]/'parts.csv'))}
netlist = list(csv.DictReader(open(E/SRC[board]/'netlist.csv')))
nets = {r['net']: r for r in csv.DictReader(open(HERE/f'nets-{board}.csv'))} if (HERE/f'nets-{board}.csv').exists() else {}

def key(p): return re.sub(r'[^A-Za-z0-9._-]', '_', p['mpn'] or p['value'])
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def rng(net):
    r = nets.get(net)
    if not r: return None
    lo, hi = num(r['normal_min_v']), num(r['normal_max_v'])
    if lo is None or hi is None: return None   # range not given: limits are reported for review
    flo, fhi = num(r['fault_min_v']), num(r['fault_max_v'])
    return lo, hi, lo if flo is None else flo, hi if fhi is None else fhi
def is_gnd(net):
    r = rng(net); return r is not None and r[0] == 0 and r[1] == 0

pads = defaultdict(dict)   # ref -> pad -> row
on_net = defaultdict(list)  # net -> [(ref,pad)]
for r in netlist:
    if not r['pad']: continue
    pads[r['ref']][r['pad']] = r
    if r['net']: on_net[r['net']].append((r['ref'], r['pad']))

def polarized(ref):
    fp = parts[ref]['footprint']
    return ref.startswith(('D_', 'LED')) or bool(re.search(r'CP_|LED_|Diode', fp))
tables, ptype = {}, {}
for ref, p in parts.items():
    if len(pads[ref]) >= 3 or (len(pads[ref]) == 2 and polarized(ref)):
        f = HERE/'pins'/f'{key(p)}.csv'
        tables[ref] = {r['pin']: r for r in csv.DictReader(open(f))} if f.exists() else None
for ref, t in tables.items():
    for pad in pads[ref]:
        ptype[(ref, pad)] = t[pad]['type'] if t and pad in t else '?'
def typ(ref, pad): return ptype.get((ref, pad), 'passive')  # parts without a table: passives

def defined(net, me):
    """A level is defined if anything other than inputs/nc/open-drain sits on the net, or it is a listed rail."""
    if is_gnd(net): return True
    others = [x for x in on_net[net] if x != me]
    return any(typ(*x) not in ('input', 'analog', 'nc', 'open_drain', '?') for x in others)
def resistor_to(net, me, want):
    for ref, pad in on_net[net]:
        if ref.startswith('R') and len(pads[ref]) == 2 and (ref, pad) != me:
            other = [r['net'] for q, r in pads[ref].items() if q != pad][0]
            rg = rng(other)
            if want == 'up' and rg and rg[1] > 0: return ref
            if want == 'down' and is_gnd(other): return ref
    return None

out = []
def emit(ref, pad, name, nl_name, net, rules, result, detail):
    r = rng(net) if net else None
    out.append(dict(ref=ref, pin=pad, name=name, netlist_name=nl_name, net=net,
                    range='' if not r else f'{r[0]:g}..{r[1]:g} (fault {r[2]:g}..{r[3]:g})',
                    rules=rules, result=result, detail=detail))

for ref, t in sorted(tables.items()):
    if t is None:
        emit(ref, '', '', '', '', 'pins file', 'NOFILE', f'no pins/{key(parts[ref])}.csv'); continue
    for pin in sorted(set(t) - set(pads[ref]), key=lambda s: (len(s), s)):
        emit(ref, pin, t[pin]['datasheet_name'], '', '', 'pad set', 'FAIL', 'datasheet pin has no footprint pad')
    for pad, nr in sorted(pads[ref].items(), key=lambda kv: (len(kv[0]), kv[0])):
        net = nr['net']
        if pad not in t:
            emit(ref, pad, '', nr['pin_name'], net, 'pad set', 'FAIL', 'footprint pad not in datasheet pin table'); continue
        d = t[pad]; res = []
        a = lambda rule, ok, why='': res.append((rule, ok, why))
        if re.sub(r'[^A-Z0-9]', '', d['datasheet_name'].upper()) != re.sub(r'[^A-Z0-9]', '', nr['pin_name'].upper()):
            a('name', None, f"netlist '{nr['pin_name']}' vs datasheet '{d['datasheet_name']}'")
        r = rng(net) if net else None
        for lim, side in ((d['abs_max_v'], 'max'), (d['abs_min_v'], 'min')):
            if not lim or not net: continue
            if num(lim) is None: a('abs_' + side, None, f'relative limit {lim}'); continue
            if r is None: a('abs_' + side, None, 'net not in nets file'); continue
            v = r[3] if side == 'max' else r[2]
            a('abs_' + side, v <= num(lim) if side == 'max' else v >= num(lim), f'{v:g} vs {lim}')
        for req in [x.strip() for x in d['required'].split(';') if x.strip()]:
            q = req.lower()
            if q == 'gnd': a(req, bool(net) and is_gnd(net), net)
            elif q == 'must not float': a(req, bool(net) and defined(net, (ref, pad)), net or 'unconnected')
            elif q == 'pull-up':
                x = bool(net) and resistor_to(net, (ref, pad), 'up')
                unused = not net or len(on_net[net]) <= 1   # an open-drain pin left open needs no pull-up
                a(req, True if x else None if unused else False, x or ('pin unused' if unused else 'none on this board'))
            elif q == 'pull-down': x = bool(net) and resistor_to(net, (ref, pad), 'down'); a(req, bool(x), x or 'none')
            elif q == 'leave open': a(req, not net or len(on_net[net]) <= 1, net)
            elif q.startswith('tie to '):
                tgt = req[7:].strip(); names = {p2: rr['pin_name'] for p2, rr in pads[ref].items()}
                pin_nets = {rr['net'] for p2, rr in pads[ref].items() if names[p2].upper() == tgt.upper() or t.get(p2, {}).get('datasheet_name', '').upper() == tgt.upper()}
                a(req, bool(net) and (net == tgt or net in pin_nets), net)
            else: a(req, None, 'free text')
        if d['type'] in ('input', 'analog') and (not net or not defined(net, (ref, pad))):
            a('floating input', False, net or 'unconnected')
        if d['type'] == 'output' and net and not is_gnd(net):  # a pin the datasheet ties to ground is not a driver
            drivers = [x for x in on_net[net] if typ(*x) == 'output']
            # pins of one part paralleled on a net are one driver
            if len({x for x, _ in drivers}) > 1: a('one driver', False, ' '.join(f'{x}.{y}' for x, y in drivers))
        if d['type'] == 'exposed_pad': a('exposed pad connected', bool(net), net or 'unconnected')
        if d['type'] == 'nc' and net and len(on_net[net]) > 1: a('nc pin', None, f'connected to {net}')
        if d['source'].startswith('UNSURE'): a('table row unsure', None, d['source'])
        result = 'FAIL' if any(ok is False for _, ok, _ in res) else 'REVIEW' if any(ok is None for _, ok, _ in res) else 'PASS'
        emit(ref, pad, d['datasheet_name'], nr['pin_name'], net, ' | '.join(x for x, _, _ in res),
             result, ' | '.join(f'{x}: {w}' for x, ok, w in res if ok is not True))

with open(HERE/f'PIN-AUDIT-{board}.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
from collections import Counter
print(board, dict(Counter(r['result'] for r in out)), 'missing nets:',
      len({r['net'] for r in out if r['net'] and r['net'] not in nets}))
