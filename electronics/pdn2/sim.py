#!/usr/bin/env python3
"""Board 2 (computer power): the cable from board 1 feeding the 12 V supply. Run: python3 sim.py  Exit 1 if a case fails.

Modelled: battery at a fixed voltage, 0.05 ohm and 0.2 to 3 uH of wire (both assumed, not measured), the input
capacitor, and the supply as a load that draws constant power. Not modelled: the supply's own control loop,
F_AUX melting, plug bounce."""
import csv,os,sys,math,re
H=os.path.dirname(os.path.abspath(__file__)); P={p['ref']:p for p in csv.DictReader(open(f'{H}/parts.csv'))}
CIN=float(re.match(r'([\d.]+)uF',P['C_BUCK_IN']['value'])[1])*1e-6*.8; ESR=.05; R=.05; bad=0
def ck(n,v,lo,hi):
    global bad; ok=(lo is None or v>=lo) and (hi is None or v<=hi); bad+=not ok; print('ok  ' if ok else 'FAIL',f'{n}: {v:.4g} [{lo}..{hi}]')
def run(vb,L,pw,v0,T,dt=2e-7):
    i=v0 and pw/v0 or 0.; vc=v0; vmin=1e9; vmax=0; ipk=0; i2t=0; late=[]
    for k in range(int(T/dt)):
        t=k*dt; v=vc+ESR*(i-(pw/max(vc,10.) if v0 else 0)); ld=pw/max(v,10.) if v0 else 0
        i+=dt*(vb-R*i-v)/L; vc+=dt*(i-ld)/CIN; ipk=max(ipk,abs(i)); vmax=max(vmax,v); vmin=min(vmin,v); i2t+=i*i*dt
        if t>T*.8: late.append(v)
    return ipk,vmax,vmin,i2t,max(late)-min(late)
PIN=300/.94
for vb in (30,42,58.8):
    for L in (2e-7,1e-6,3e-6):
        z=vb*vb/PIN; ck(f'{vb} V {L*1e6:g} uH: cable impedance peak under 1/6 of the supply input resistance',math.sqrt(L/CIN)+R+ESR,None,z/6)
        *_,rip=run(vb,L,PIN,vb*.9,.02); ck(f'{vb} V {L*1e6:g} uH: full load, started 10 % low, rings out (V left)',rip,None,.2)
    ipk,vmax,_,i2t,_=run(vb,1e-6,0,0,.004); print(f'info {vb} V battery plugged in, empty capacitor: peak {ipk:.0f} A, {i2t:.2f} A2s (F_AUX limit not checked)')
    ck(f'{vb} V: capacitor peak under the 100 V input part rating (V)',vmax,None,100)
print('RESULT','all cases pass' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
