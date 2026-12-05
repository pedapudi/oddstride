from surf_cmp import *
F=fusion(['Coherent shoulder enclosure']); S=sc(['enclosure_rt.sc'])
Fu=F.slice_plane([0,0,52.4],[0,0,1],cap=False)
print('Fusion cover above deck bbox',bb(Fu),'vol full',round(F.volume/1000,1),'S bbox',bb(S))
for z in (55,66,80,95,105,110):
    row=[]
    for nm,m in (('F',Fu),('S',S)):
        sec=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
        if sec is None: row.append((nm,None)); continue
        b=sec.bounds; row.append((nm,np.round(b[0][:2],1).tolist(),np.round(b[1][:2],1).tolist()))
    print('z',z,row)
# side outline max z at x bins
for nm,m in (('F',Fu),('S',S)):
    v=m.vertices; out=[]
    for x in (-140,-100,-50,0,50,90,100,105,110):
        s=v[np.abs(v[:,0]-x)<2]; out.append((x,round(float(s[:,2].max()),1) if len(s) else None))
    print(nm,'crown z by x',out)
for ax,nmv in (([0,2],'side XZ'),([0,1],'top XY'),([1,2],'front YZ')):
    print(silh(Fu,S,ax,nmv))
