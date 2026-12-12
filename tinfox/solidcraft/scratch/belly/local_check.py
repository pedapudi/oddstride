from study import inserts,cmd,dump,D,execute
from concurrent.futures import ThreadPoolExecutor
def static(v):
    actual=inserts(v)
    new=['Hull','Hull (PullDoor:1)','Keel' if v==1 else 'ShearWeb']
    targets=['Deck','Floor','BayBracket','PackReceiver','M18Pack','M18Pack (PackRight:2)','EndFrame','EndFrame (EndFrameFront:2)']
    n=f'placed_{v}'
    actual.append(cmd('inspect.measure',names_only=True))
    dump(D/(n+'_names.json'),actual)
    execute(n+'_names',['run',D/(n+'_names.json'),'--results','--quiet','--json-out',D/(n+'_names_out.json')])
    import json
    j=json.loads((D/(n+'_names_out.json')).read_text())[-1]
    names=[b.get('name') for b in j['bodies']]
    new=[s for s in names if s.startswith(('Hull','Keel','ShearWeb','Chine','RollSkin','PackDoor'))]
    other=[s for s in names if s not in new and not s.startswith(('Sensor','RollRetainer'))]
    pairs=[[a,b] for i,a in enumerate(new) for b in other+new[:i]]
    actual[-1]=cmd('inspect.clearance',pairs=pairs,clearance=0.01)
    dump(D/(n+'.json'),actual)
    execute(n,['run',D/(n+'.json'),'--results','--quiet','--json-out',D/(n+'_out.json')])
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(static,[1,2]))
