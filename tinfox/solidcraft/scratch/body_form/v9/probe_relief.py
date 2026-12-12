import sys; sys.path.insert(0,'/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9'); sys.path.insert(0,'/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form')
import numpy as np, sweep9
X=np.arange(176,202,3.); Y=np.array([24,26,28,30,31.5,33.5]); Z=np.array([42.8,45,48,52,56])
G=np.stack(np.meshgrid(X,Y,Z,indexing='ij'),-1).reshape(-1,3); d=sweep9.swept(G).reshape(len(X),len(Y),len(Z))
for j,z in enumerate(Z):
    print('Z',z); print('     '+' '.join(f'{y:6.1f}' for y in Y))
    for i,x in enumerate(X): print(f'{x:5.0f}'+' '.join(f'{d[i,k,j]:6.2f}' for k in range(len(Y))))
# skin at X 40..70, Y 92..100.3, Z 44..70
X=np.arange(40,72,4.); Y=np.array([94,96,98,100.3]); Z=np.array([46,52,58,64,70,78])
G=np.stack(np.meshgrid(X,Y,Z,indexing='ij'),-1).reshape(-1,3); G2=G*[1,-1,1]; d=np.minimum(sweep9.swept(G),sweep9.swept(G2)).reshape(len(X),len(Y),len(Z))
for i,x in enumerate(X): print('skin X',x, [[round(float(d[i,k,j]),1) for k in range(len(Y))] for j in range(len(Z))])
