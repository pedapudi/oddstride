"""Summarise failures of one or more motion_check result files (union over files)."""
import json,sys
from collections import defaultdict
D='scratch/topD/port_harness/'
fails=defaultdict(dict);worst={}
for f in sys.argv[1:]:
    d=json.load(open(D+f+'.json'))
    for rule,cases in d['rules'].items():
        for case,rec in cases.items():
            w=rec['worst']
            if w and (rule not in worst or w[0]<worst[rule][0]): worst[rule]=w
            for name,row in rec['failures'].items():
                p=fails[rule].get(name)
                if p is None or row[0]<p[0] or (row[3] and not p[3]): fails[rule][name]=row
for rule in worst:
    m=fails.get(rule,{})
    print('== %s: %d failing; worst %s'%(rule,len(m),[round(worst[rule][0],3)]+worst[rule][1:3]))
    for n,r in sorted(m.items()): print('   %-62s %6.2f %-8s %s'%(n,r[0],r[2],'HIT' if r[3] else ''))
d=json.load(open(D+sys.argv[1]+'.json'))
bad={k:v for k,v in d['min_radius_mm'].items() if v[0]+1e-6<v[1]}
print('radius below rule:',bad)
