from gate import *
def update():
    changed=('Cover','Door','Carrier')
    c=[q for q in body() if q['params']['name'] in changed]
    old=read(D/'static_positions.json'); n=len(body())
    c+=old[n:]
    assembly('revised_positions',c)
    records=json.loads((D/'revised_positions_placements.json').read_text())
    a=[v for rec in records[:3] for v in rec['bodies']]
    l=[v for rec in records[3:] for v in rec['bodies']]
    cli('revised_query',['run',save('revised_query',[C('inspect.clearance',bodies=a,against=l,clearance=.02)]),'--in',D/'revised_positions.sc','--quiet','--results','--json-out',D/'revised_results.json'],110)
    original=json.loads((D/'static_positions_placements.json').read_text())
    skip={v for rec in original if rec['name'] in changed for v in rec['bodies']}
    oldj=json.loads((D/'static_results.json').read_text())[-1];newj=json.loads((D/'revised_results.json').read_text())[-1]
    source={v:rec['name'] for rec in original for v in rec['bodies']};target={v:rec['name'] for rec in records for v in rec['bodies']}
    out={}
    for cat in ('overlaps','unchecked','near'):
        out[cat]=[]
        for j,lk,s in [(oldj,source,skip),(newj,target,set())]:
            for hit in j[cat]:
                if hit['a'] in s:continue
                out[cat].append(dict(hit,body_part=lk[hit['a']],leg_group=lk[hit['b']]))
    (D/'final_gate.json').write_text(json.dumps(out,indent=1))
    from collections import Counter
    print(Counter(e['leg_group'].split('_')[0] for e in out['overlaps']),len(out['unchecked']))
if __name__=='__main__':update()
