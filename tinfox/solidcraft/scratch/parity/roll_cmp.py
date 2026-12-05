from surf_cmp import *
LEG=(221.9,68.0,0.0)
def run(name,fs,parts,anti=()):
    F=fusion(fs,anti=anti); S=sc(parts,LEG)
    print(name,'F',bb(F),'S',bb(S))
    for ax,nmv in (([0,2],'side XZ'),([0,1],'top XY'),([1,2],'front YZ')):
        print('  ',silh(F,S,ax,nmv))
run('carrier(hip cup)',['FL integrated leg','Rear-loaded integral hip cup'],['carrier.sc'])
run('roll housing',['FL integrated leg','Through-bored bearing housing'],['roll_housing.sc'])
