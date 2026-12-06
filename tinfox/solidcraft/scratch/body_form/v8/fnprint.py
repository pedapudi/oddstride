import numpy as np
d=np.load('freeneck.npz'); X,Z,w=d['X'],d['Z'],d['w']
print('Z   ', ' '.join(f'{int(v):4d}' for v in Z))
for i,x in enumerate(X): print(f'{int(x):4d}', ' '.join(f'{v:4.0f}' for v in w[i]))
