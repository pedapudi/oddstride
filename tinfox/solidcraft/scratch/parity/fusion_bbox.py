# reads only the Fusion mesh cache (numpy), no kit imports
import gzip, json, numpy as np, sys
K='/home/sunil/git/oddstride/tinfox/proposals/sculpted/model/fusion_native/kit/cache/'
head=json.load(gzip.open(K+'scenes/Tinfox@v79-tol0.005.json.gz','rt'))
rows=[]
for i in head['instances']:
    z=np.load(K+'meshes/%s.npz'%i['mesh']); v=z['v'].astype(float)
    T=np.array(i['T'],float).reshape(4,4)
    # T is row-major with translation in column 3 (indices 3,7,11)
    w=v@T[:3,:3].T+T[:3,3]
    vol=0.0
    f=z['f']; a,b,c=w[f[:,0]],w[f[:,1]],w[f[:,2]]
    vol=np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6/1000
    rows.append(dict(key=i['key'],comp=i['component'],pn=i['part_number'],src=i['src'],min=w.min(0).round(2).tolist(),max=w.max(0).round(2).tolist(),vol_cm3=round(vol,2),n=len(w)))
json.dump(dict(version=head['version'],refs=head['refs'],rows=rows),open('fusion_v79_bboxes.json','w'),indent=0)
print(head['version'],head['refs'],len(rows))
