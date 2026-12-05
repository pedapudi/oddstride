from surf_cmp import *
F=trimesh.util.concatenate([fusion(['Low sensor hood and compound front face']),fusion(['Rail-mounted sensor cradle'])])
S=sc(['head_cradle.sc','sensor_fascia.sc'])
print('F bbox',bb(F),'S bbox',bb(S))
for ax,nmv in (([0,2],'side XZ'),([0,1],'top XY'),([1,2],'front YZ')): print(silh(F,S,ax,nmv))
Sc=sc(['head_cradle.sc']);Sf=sc(['sensor_fascia.sc']);print('cradle bbox',bb(Sc),'fascia bbox',bb(Sf))
Fh=fusion(['Low sensor hood and compound front face']);print('hood bbox',bb(Fh))
# front face x max by |y|<60 and vertical extents of the front face
for nm,m in (('F hood',Fh),('S fascia',Sf)):
    v=m.vertices; print(nm,'front x max',round(v[:,0].max(),1),'y',round(v[:,1].min(),1),round(v[:,1].max(),1),'z',round(v[:,2].min(),1),round(v[:,2].max(),1))
