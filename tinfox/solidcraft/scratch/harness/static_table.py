import json, sys
d=json.load(open(sys.argv[1]))
rows=[]
for rel,v in d['overlaps'].items():
    for o in v: rows.append((o['a'],o['b'],rel,o['overlap_mm3'],o['depth_mm']))
new=lambda x: any(k in x for k in ('Harness','Breakout','CompPower','KeepoutBreak'))
H=[r for r in rows if new(r[0]) or new(r[1])]
print('overlaps not involving harness/new boards:', [(r[0],r[1],r[3]) for r in rows if r not in H])
hh=[r for r in H if 'Harness' in r[0] and 'Harness' in r[1]]
print('harness-harness pairs (shared junctions):', len(hh))
for r in sorted([r for r in H if r not in hh], key=lambda r: -r[3]):
    print(f'{r[0]:28s} | {r[1]:30s} {r[2]:16s} {r[3]:8.0f} mm3 depth>={r[4]}')
near=[n for v in d['near'].values() for n in v if new(n['a']) or new(n['b'])]
print('near (<1 mm):', [(n['a'],n['b'],n['mm']) for n in near if not ('Harness' in n['a'] and 'Harness' in n['b'])])
