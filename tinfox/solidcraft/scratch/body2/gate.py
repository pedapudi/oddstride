from scenes import *
def four_poses():
    for s in (62,-62):
        c=read(D/f'tuck{s}.json')
        for e in c[:-1]:
            p=e['params']
            if p['joint'].endswith('hip'):p['value']=30
            if p['joint'].endswith('knee'):p['value']=-60
        n=f'stand{s}'
        cli(n,['run',save(n,c),'--in',ROOT/'build/asm_lite_el/tinfox.sc','--results','--quiet','--json-out',D/(n+'_pose.json')])
    for state in ('stand62','stand-62','tuck62','tuck-62'):
        poses=json.loads((D/(state+'_pose.json')).read_text())[-1]['components']
        lookup={c['name']:c for c in poses}
        for q in legs():
            p=q['params'];n=p['name']
            if n.endswith('rollfixed'):continue
            a=np.array(lookup[n]['occurrences'][0]['transform']).T[:3].copy()
            a[0,3]+=DX*(1 if n[0]=='F' else -1)
            p.update(name=state+'_'+n,matrix=a.ravel().tolist());yield q
def main():
    c=body()+legs()+list(four_poses())
    assembly('static_positions',c)
    j=json.loads((D/'static_positions_placements.json').read_text());nb=len(body())
    b=[v for k in j[:nb] for v in k['bodies']];l=[v for k in j[nb:] for v in k['bodies']]
    cli('static_query',['run',save('static_query',[C('inspect.clearance',bodies=b,against=l,clearance=.02)]),'--in',D/'static_positions.sc','--quiet','--results','--json-out',D/'static_results.json'],115)
if __name__=='__main__':main()
