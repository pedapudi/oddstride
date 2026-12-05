import sys, json, numpy as np
sys.path.insert(0,'../leg_form'); import compare
from shapely.geometry import Polygon
T=json.load(open('../leg_form/targets.json')); tgt=Polygon(T['outlines_xz']['foot'])
B=compare.silhouette([compare.load('../../build/foot.sc')])
dev=[]
for p in compare.sample(B):
    d=tgt.exterior.distance(p); dev.append((p.x,p.y,d if not tgt.contains(p) else -d))
for p in compare.sample(tgt):
    d=B.exterior.distance(p); dev.append((p.x,p.y,-d if not B.contains(p) else d))
dev=np.array(dev)
print('foot bbox target',tgt.bounds,'build',B.bounds)
for lo in (-1e9,-298.5):
    m=dev[:,1]<=-298.5 if lo>-1e8 else dev[:,1]<1e9
    print('z<=-298.5' if lo>-1e8 else 'all','max|d| %.2f  max out %.2f max in %.2f rms %.2f'%(np.abs(dev[m,2]).max(),dev[m,2].max(),-dev[m,2].min(),np.sqrt((dev[m,2]**2).mean())))
# sole lowest point
print('lowest build z',B.bounds[1],'target',tgt.bounds[1])
