#!/usr/bin/env python3
"""Board 2 (computer power): the cable from board 1 feeding the 12 V supply. Run: python3 sim.py  Exit 1 if a case fails.

Modelled: battery at a fixed voltage, 0.05 ohm and 0.2 to 3 uH of wire (both assumed, not measured), the input
network as built (the C_BUCK_HF ceramics on the bus; the C_BUCK_IN polymer through its two series damping
resistors, R_BUCK_DAMP_1 and _2), and the supply as a load that draws constant power at its 150 W rating.
Not modelled: the supply's own control loop, F_AUX melting, plug bounce."""
import csv,os,sys,math,re,cmath
H=os.path.dirname(os.path.abspath(__file__)); P={p['ref']:p for p in csv.DictReader(open(f'{H}/parts.csv'))}
sys.path.insert(0,H)
from ramped_input import CERAMICS, POLYMER_ESR
val=lambda ref,unit:float(re.match(r'([\d.]+)'+unit,P[ref]['value'])[1])
CP=val('C_BUCK_IN','uF')*1e-6*.8                                  # polymer, -20 %
RD=sum(val(r,'ohm') for r in P if r.startswith('R_BUCK_DAMP_'))     # series damping
CC=CERAMICS*val('C_BUCK_HF_1','uF')*1e-6*.5                         # ceramics, about half left at 30-58.8 V bias (estimate)
ESR=max(POLYMER_ESR); R=.05; bad=0
def ck(n,v,lo,hi):
    global bad; ok=(lo is None or v>=lo) and (hi is None or v<=hi); bad+=not ok; print('ok  ' if ok else 'FAIL',f'{n}: {v:.4g} [{lo}..{hi}]')
def zpeak(L):
    """Largest magnitude of the input network's impedance seen by the supply, 100 Hz to 1 MHz."""
    best=0.
    for k in range(400):
        w=2*math.pi*100*10**(k/100)
        z=1/(1/(R+1j*w*L)+1j*w*CC+1/(RD+ESR+1/(1j*w*CP))); best=max(best,abs(z))
    return best
def run(vb,L,pw,v0,T,dt=2e-8):
    """Cable current i, ceramic bus vc, polymer vp behind RD+ESR; the load draws pw from the bus."""
    i=v0 and pw/v0 or 0.; vc=vp=v0; vmin=1e9; vmax=0; ipk=0; i2t=0; late=[]
    for k in range(int(T/dt)):
        t=k*dt; ld=pw/max(vc,10.) if v0 else 0; ip=(vc-vp)/(RD+ESR)
        i+=dt*(vb-R*i-vc)/L; vc+=dt*(i-ld-ip)/CC; vp+=dt*ip/CP
        ipk=max(ipk,abs(i)); vmax=max(vmax,vc); vmin=min(vmin,vc); i2t+=i*i*dt
        if t>T*.8: late.append(vc)
    return ipk,vmax,vmin,i2t,max(late)-min(late)
PIN=150/.94
for vb in (30,42,58.8):
    for L in (2e-7,1e-6,3e-6):
        z=vb*vb/PIN; ck(f'{vb} V {L*1e6:g} uH: input network impedance peak under 1/6 of the supply input resistance (ohm)',zpeak(L),None,z/6)
        *_,rip=run(vb,L,PIN,vb*.9,.01); ck(f'{vb} V {L*1e6:g} uH: full load, started 10 % low, rings out (V left)',rip,None,.2)
    ipk,vmax,_,i2t,_=run(vb,1e-6,0,0,.002); print(f'info {vb} V battery plugged in, empty capacitors: peak {ipk:.0f} A, {i2t:.2f} A2s (F_AUX limit not checked)')
    ck(f'{vb} V: bus peak at plug-in under the 100 V input part rating (V)',vmax,None,100)
print('RESULT','all cases pass' if not bad else f'{bad} FAILED'); sys.exit(bool(bad))
