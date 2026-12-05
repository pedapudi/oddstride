import json,sys,glob
for k in ('stand','selfright','sit','tucked'):
    try: d=json.load(open(f'scratch/harness2/cmp_{sys.argv[1]}_{k}.json'))
    except Exception as e: print(k,'missing',e); continue
    rows=[r for r in d['rows'] if 'Harness' in r['a'] or 'Harness' in r['b']]
    bad=[(r['a'],r['b'],r['sc_mm']) for r in rows if r['sc_mm']<=0.0001]
    near=sorted(rows,key=lambda r:r['sc_mm'])[:3]
    print(k,'clamped',d['clamped'],'| contacts',len(bad),bad[:8],'| min',[(r['a'][8:],r['b'][:14],r['sc_mm']) for r in near])
