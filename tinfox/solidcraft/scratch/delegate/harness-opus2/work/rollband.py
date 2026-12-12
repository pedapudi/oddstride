import sys, numpy as np
leg=sys.argv[1]; R0,R1=float(sys.argv[2]),float(sys.argv[3])
d=np.load(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.npz')
sb,ab,rb=d['sb'],d['ab'],d['rb']
k=(rb[:-1]+2>R0)&(rb[:-1]<R1)
groups=[g for g in ('occ_fixed','occ_legW','occ_car','occ_legC')]
print(f'{leg} band r {R0}-{R1}: per s, occupied alpha (4 deg cells), # = occupied; columns alpha -180..180')
print('      '+''.join('|' if a%90==0 else ' ' for a in ab[:-1]))
for g in groups:
    O=d[g][:,:,k].any(2)
    print(g)
    for j in range(0,len(sb)-1,2):
        if sb[j]<90 or sb[j]>230: continue
        print('%5.0f '%sb[j]+''.join('#' if O[i,j] or O[i,j+1] else '.' for i in range(len(ab)-1)))
