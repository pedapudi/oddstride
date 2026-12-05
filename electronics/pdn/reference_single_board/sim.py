#!/usr/bin/env python3
"""SPICE runs for the power board (uses libngspice). Run: python3 sim.py  Exit 1 if a case fails.

What is modelled: battery + cable, shunt, two main FETs as one level-1 switch, the controller's measured
delays, precharge FET and resistors, motor rail capacitors, standby load, the soft turn-on.
What is not: the real FET die, trace inductance, heat spreading in the board, the exact controller silicon.
Heat in a FET is worked out as power x time through the datasheet thermal curve, for ONE FET taking all of it."""
import ctypes as C, csv, math, os, re, sys, itertools
HERE=os.path.dirname(os.path.abspath(__file__))
P={p['ref']:p for p in csv.DictReader(open(f'{HERE}/parts.csv'))}
def val(r):
    m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',P[r]['value'].replace('ohm','')); return float(m[1])*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]
class V(C.Structure): _fields_=[('n',C.c_char_p),('t',C.c_int),('f',C.c_short),('r',C.POINTER(C.c_double)),('c',C.c_void_p),('l',C.c_int)]
L=C.CDLL('libngspice.so.0'); L.ngGet_Vec_Info.restype=C.POINTER(V); out=[]
F=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_int,C.c_void_p); X=C.CFUNCTYPE(C.c_int,C.c_int,C.c_bool,C.c_bool,C.c_int,C.c_void_p)
_pr=F(lambda s,i,u:(out.append(s.decode(errors='replace')),0)[1]); _st=F(lambda s,i,u:0); _ex=X(lambda *a:0)
L.ngSpice_Init(_pr,_st,_ex,None,None,None,None)
def run(net):
    out.clear(); ls=[x for x in net.strip().split('\n')]; a=(C.c_char_p*(len(ls)+1))(*[x.encode() for x in ls],None)
    assert L.ngSpice_Circ(a)==0,out[-6:]
    L.ngSpice_Command(b'run'); err=[o for o in out if 'Timestep too small' in o or 'simulation(s) aborted' in o or 'singular' in o.lower()]
    if err: raise RuntimeError(err[0])
def vec(n):
    p=L.ngGet_Vec_Info(n.encode()); assert p,n; v=p.contents; return [v.r[i] for i in range(v.l)]
bad=0
def ck(name,v,lo=None,hi=None):
    global bad; ok=math.isfinite(v) and (lo is None or v>=lo) and (hi is None or v<=hi); bad+=not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {v:.4g} [{'' if lo is None else lo}..{'' if hi is None else hi}]")
# max transient thermal impedance, K/W, single pulse: IPT015N10N5 diagram 4, read by eye and rounded UP. IPB017N10N5LF diagram 4 is the same or lower.
ZT=[(1e-6,.0018),(1e-5,.008),(1e-4,.031),(1e-3,.11),(1e-2,.21),(1e-1,.39),(10,.40)]
def Z(t):
    t=max(t,1e-6); 
    for (a,x),(b,y) in zip(ZT,ZT[1:]):
        if t<=b: return math.exp(math.log(x)+(math.log(y)-math.log(x))*(math.log(t)-math.log(a))/(math.log(b)-math.log(a)))
    return ZT[-1][1]
def rise(t,p,n=500):
    """peak junction rise: power averaged into n equal time bins (keeps the energy), then superposed on the curve"""
    cum=[0.]
    for j in range(1,len(t)): cum.append(cum[-1]+(p[j]+p[j-1])/2*(t[j]-t[j-1]))
    thr=cum[-1]*1e-3; a=next(j for j in range(len(t)) if cum[j]>thr)-1; b=next(j for j in range(len(t)) if cum[j]>=cum[-1]-thr)
    t0,t1=t[max(a,0)],t[b]; h=(t1-t0)/n; e=[]; j=0
    for k in range(n+1):
        x=t0+k*h
        while j<len(t)-2 and t[j+1]<x: j+=1
        e.append(cum[j]+(cum[j+1]-cum[j])*(x-t[j])/(t[j+1]-t[j]))
    pw=[(e[k+1]-e[k])/h for k in range(n)]; zs=[0]+[Z0(k*h) for k in range(1,n+1)]
    return max(sum(pw[m]*(zs[k-m]-zs[k-m-1]) for m in range(k)) for k in range(1,n+1))
def Z0(t): return ZT[0][1]*math.sqrt(t/1e-6) if t<1e-6 else Z(t)
RS=val('R_SHUNT'); RISCP=val('R_HS_ISCP'); RIW=val('R_HS_IWRN'); RSET=val('R_HS_SET')
VB=[30,42,58.8]
NPCH=sum(r.startswith('R_PCH_') and P[r]['value'].startswith('10ohm') for r in P)
RP=10/NPCH; RG=val("R_HS_G1")
MOS="VDMOS(nchan Vto=2.7 Kp=180 Rd=0.4m Rs=0.2m Cgdmin=0.16n Cgdmax=4n Cgs=24n Lambda=0.001 Rds=1e7)"   # two IPT015N10N5
def power(vb,Rb,Lb,evt,rl_on,t_stop,trip=None,tstep='20n',cbus=440e-6,vbus0=None,start_on=True,hold=0,esr=.02,lsh=100e-9,i0=0,tsh='20u'):
    """evt: 'short' puts rl_on ohm across the rail at 20 us. trip=(time the gate is pulled)"""
    g=('VG gx s PULSE(11.7 0 %g 10n 10n 1 2)'%trip if start_on else 'VG gx s PWL(0 0 20u 0 20.1u 11.7 %g 11.7 %g 0)'%(trip,trip+1e-8)) if trip else ('VG gx s 11.7' if start_on else 'VG gx s PULSE(0 11.7 20u 100n 100n 1 2)')
    sw=f'LS s sx {lsh} IC=0\nRLS s sx 20\nVT t 0 PULSE(0 1 {tsh} 100n 100n 1 2)\nBS sx 0 I=V(sx)*(V(t)/{rl_on}+1e-6)' if evt=='short' else ''
    v0=vb if vbus0 is None else vbus0
    run(f'''x
VB a 0 {vb}
RB a b {Rb}
LB b c {Lb} IC={i0}
CB c cb 220u IC={vb}
RCB cb 0 0.08
CC c cc1 9.4u IC={vb}
RCC cc1 cc2 0.004
LCC cc2 0 10n IC=0
BTV c 0 I={{V(c)>66.7 ? (V(c)-66.7)/0.09 : 0}}
RSH c d0 {RS}
LSH d0 d 10n IC=0
RLSH d0 d 5
M1 d g s s MX
COSS d s 3n
RSN d sn 2
CSN sn s 1n
.model MX {MOS}
{g}
RG gx g {RG/2+1.34}
CO s co {cbus} IC={v0}
RCO co 0 {esr}
BH s 0 I={hold}*(V(s)>5?1:V(s)>0?V(s)/5:0)
DN 0 s DX
.model DX D(Is=1e-6 Rs=4m N=1.05)
{sw}
.options reltol=2e-3 abstol=1e-6 vntol=1e-4 itl4=200 gmin=1e-9 method=gear
.tran {tstep} {t_stop} UIC
.end''')
    return vec('time'),vec('v(c)'),vec('v(d0)'),vec('v(d)'),vec('v(s)'),vec('v(g)')
VS_MAX=0
print('-- hard short on the motor rail while running (one trip per case; shunt current, FET heat for ONE of the two FETs carrying all)')
worstE=0; hi=lambda c:15.6e-6*1.0
res=[]
for vb,Rb,Lb,rs,ls in itertools.product(VB,(.015,.06),(.5e-6,1.5e-6),(.002,.05),(50e-9,500e-9)):
    ISC=17.6e-6*(RISCP*1.01+600)/(RS*.99)      # latest possible trip level
    t,c,d0,d,s_,g=power(vb,Rb,Lb,'short',rs,60e-6,lsh=ls,hold=60,i0=60)
    i=[(a-b)/RS for a,b in zip(c,d0)]
    k=next((j for j in range(len(t)) if t[j]>20e-6 and i[j]>ISC),None)
    if k is None: ck(f'trip level reached in case {vb,Rb,Lb,rs,ls}',max(i),ISC); continue
    t,c,d0,d,s_,g=power(vb,Rb,Lb,'short',rs,60e-6,trip=t[k]+1.6e-6,lsh=ls,hold=60,i0=60)
    i=[(a-b)/RS for a,b in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>19e-6]
    p=[max(0,(d[j]-s_[j])*i[j]) for j in w]
    res.append((rise([t[j] for j in w],p),max(i[j] for j in w),max(c[j] for j in w),max(d[j]-s_[j] for j in w),min(s_[j] for j in w),(vb,Rb,Lb,rs,ls)))
for n,k,lo,hi_ in (('worst FET heat rise, hard short (K; 90 C start, 175 C limit, 1.5x margin = 57)',0,None,57),('worst shunt current (A; FET pulse rating 1200)',1,None,1200),
  ('worst VBAT_PROT overshoot at cut-off (V; supply bricks 80 max)',2,None,80),('worst FET voltage (V; 100 rated)',3,None,90)): 
    w=max(res,key=lambda r:r[k]); ck(n,w[k],lo,hi_); print('      case V,Rb,Lb,Rshort,Lshort =',w[5])
w=min(res,key=lambda r:r[4]); ck('worst motor-rail undershoot (V; switch chip -30)',w[4],-30); print('      cases run:',len(res))
print('-- precharge and switch-on (motor rail 0.4 and 4 mF, standby 0 and 0.48 A, resistor +/-5 %, hot resistor +5 %)')
T1,B1=val('R_VB_T'),val('R_VB_B'); T2,B2=val('R_VP_T1')+val('R_VP_T2'),val('R_VP_B')
ratio=(B2/(T2+B2))/(B1/(T1+B1)); off=lambda vb:.009/(vb*B2/(T2+B2))     # comparator 9 mV
win=[val('R_CW_DIS')*val('C_WIN')*math.log(2)*k for k in (.7*.99*.97,1.2*1.01*1.05)]     # capacitor -30/+20 % (tolerance, bias, heat), resistor, 5 V rail and reference
tmin,tmax=min(win),max(win); print(f'   ready at {ratio:.3f} of battery; window {tmin*1e3:.0f}..{tmax*1e3:.0f} ms')
worst_t=0; worst_step=0; worst_reach=1e9
for vb,cb,hold,k in itertools.product(VB,(.4e-3,4e-3),(0,.48),(.95,1.10)):
    R=RP*k+.05
    run(f'p\nVB a 0 {vb}\nRP a s {R}\nCO s 0 {cb} IC=0\nBH s 0 I={hold}*(V(s)>12?1:V(s)/12)\n.tran 20u 0.2 UIC\n.end')
    t,v=vec('time'),vec('v(s)'); hi=(ratio*1.006+off(vb)); lo=(ratio*.994-off(vb))
    worst_reach=min(worst_reach,v[-1]/vb-hi); tr=next((t[j] for j in range(len(t)) if v[j]>=hi*vb),9); worst_t=max(worst_t,tr); worst_step=max(worst_step,vb*(1-lo))
ck('slowest time to reach ready (s) inside the shortest window',worst_t,None,tmin); ck('room above the highest ready level (fraction of battery)',worst_reach,.003)
ck('largest voltage step at switch-on (V)',worst_step,None,6)
print('-- switch-on step: does the overcurrent trip see it? (latest, highest trip level for a real fault is checked above; here the lowest)')
ISCmin=13.7e-6*(RISCP*.99+600)/(RS*1.01); IOCmin=11.9*RSET/(RS*1.01*RIW*1.01)*.954; tOC=1.2*val('C_HS_TMR')*.9/91e-6
print(f'   lowest short trip {ISCmin:.0f} A; lowest overcurrent trip {IOCmin:.0f} A lasting {tOC*1e3:.2f} ms')
pk=0; dur=0; bad_c=None; ok_r=[]
for vb,cb,Rb in itertools.product(VB,(.4e-3,4e-3),(.02,.06)):
    st=vb*(1-(ratio*.994-off(vb)))
    t,c,d0,d,s_,g=power(vb,Rb,1e-6,'on',1,4e-3,tstep='1u',cbus=cb,vbus0=vb-st,start_on=False,hold=.48,esr=.02)
    i=[(x-y)/RS for x,y in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>20e-6]; m=max(i[j] for j in w); over=sum(t[j]-t[j-1] for j in w[1:] if i[j]>IOCmin)
    pk=max(pk,m); dur=max(dur,over)
    if m>ISCmin or over>tOC: ok_r.append((vb,cb,Rb,round(m),over))
ck('largest switch-on current (A) vs lowest short trip',pk,None,ISCmin); ck('longest time above the lowest overcurrent level (s)',dur,None,tOC)
for o in ok_r: print('      would trip and refuse to start (safe):',o)
print('-- precharge into a shorted rail: resistor heat and precharge FET heat')
Rv=[10*.95,10*1.05]; Ep=(58.8/Rv[0])**2*Rv[0]*tmax; ck('energy in each resistor, window runs out (J; datasheet overload 50 W x 5 s = 250 J)',Ep,None,250)
print(f'OPEN resistor pulse power {58.8**2/Rv[0]:.0f} W for {tmax*1e3:.0f} ms is above any published test (50 W for 5 s); bench test it')
# the G pin charges the gate with 72 uA (datasheet minimum), rail shorted, so the FET crosses its half-on region slowly
def pch(model,ciss):
    run(f"p\nVB d 0 58.8\nM1 d g s s MX\n.model MX {model}\nCG g s {ciss}\nRR s 0 {RP*.95}\nIG 0 g 72u\nDZ g zc DX\nBZ zc s V=11\n.model DX D(Is=1e-9)\n.options method=gear\n.tran 5u 12m UIC\n.end")
    t,d,s_=vec('time'),vec('v(d)'),vec('v(s)'); i_=[x/(RP*.95) for x in s_]; return t,[d[k]-s_[k] for k in range(len(t))],i_
t,vds,i_=pch("VDMOS(nchan Vto=3.3 Kp=90 Rd=0.6m Rs=0.3m Cgdmin=0.15n Cgdmax=3n Cgs=10n Rds=1e7)",'1p')
w=[vds[k]*i_[k] for k in range(len(t))]; pkw=max(w); half=sum(t[k]-t[k-1] for k in range(1,len(t)) if w[k]>pkw/2); r=rise(t,w)
print(f'   precharge FET: peak {pkw:.0f} W, above half of that for {half*1e3:.2f} ms')
ck('precharge FET heat rise into a short (K; 90 C start, 150 C limit, 1.5x margin = 40)',r,None,40)
# 1 ms safe-area current at 29 V read off IPB017N10N5LF diagram 3: about 45 A at 25 C; x0.48 for a 90 C case
ck('precharge FET safe area: allowed A over actual A at half voltage',45*.48/(29.4/(RP*.95)),1.5)
if half>1e-3: ck('time half-on must be under the 1 ms line used above (s)',half,None,1e-3)
print('-- rail already shorted when the main FETs turn on')
t0=power(58.8,.015,.5e-6,'short',.002,60e-6,lsh=50e-9,start_on=False,vbus0=0,tsh='1u'); i=[(x-y)/RS for x,y in zip(t0[1],t0[2])]; tt=t0[0]
ISC=17.6e-6*(RISCP*1.01+600)/(RS*.99); k=next((j for j in range(len(tt)) if tt[j]>20e-6 and i[j]>ISC),None); flagged=k is not None
ck('short at turn-on reaches the trip level (1 = yes)',float(flagged),1)
if flagged:
    t,c,d0,d,s_,g=power(58.8,.015,.5e-6,'short',.002,60e-6,lsh=50e-9,start_on=False,vbus0=0,tsh='1u',trip=tt[k]+1.6e-6)
    i=[(x-y)/RS for x,y in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>19e-6]
    ck('FET heat, short at turn-on (K)',rise([t[j] for j in w],[max(0,(d[j]-s_[j])*i[j]) for j in w]),None,57)
print('-- start/stop logic, built from the real netlist.csv (R, C, diodes, comparators, transistors, E-stop and arm contacts)')
NL={}
for x in csv.DictReader(open(f'{HERE}/netlist.csv')): NL.setdefault(x['ref'],{})[x['pad']]=x['net']
def logic(vb,arm,estop,bus,fault,tstop,k=1.0,off=0.0,mid=1.0,v5=5.1,vcw0=5.0,sag=None):
    """arm/estop/bus/fault: PWL text. bus is the motor-rail voltage; fault>0 pulls FAULT_N like an over-current trip."""
    nm=lambda n:'0' if n=='PWR_GND' else {'+5V_PRI':'v5','VBAT_PROT':'vb','BAT_MID_IN':'vm','VBUS_MOTOR':'vbus'}.get(n,n.lower())
    L=['logic','VB vb 0 '+(f'PWL({sag})' if sag else str(vb)),f'V5 v5 0 {v5}',f'EM vm 0 vb 0 {.5*mid}',f'VBUS vbus 0 PWL({bus})',f'VARM arm 0 PWL({arm})',f'VES es 0 PWL({estop})',f'VFL fl 0 PWL({fault})',
       '.model D4 D(Is=4n N=1.8 Rs=1)','.model DZ D(Is=1e-12 BV=15 IBV=5m)','BARM estop_loop_a arm_loop_b I=V(estop_loop_a,arm_loop_b)*(V(arm)>2.5?20:1e-9)',
       'BARMO arm_loop_b 0 I=V(arm_loop_b)*(V(arm)>2.5?0:20)','BES arm_loop_b loop_sense I=V(arm_loop_b,loop_sense)*(V(es)>2.5?20:1e-9)','BFL fault_n 0 I=V(fault_n)*(V(fl)>2.5?0.01:0)']
    for r,p in P.items():
        c=NL.get(r,{}); u=[nm(c.get(str(a),'')) for a in range(1,9)]
        use=p['subsystem']=='SEQ' and r not in('C_CMP_MID','C_CMP_A') or r in('R_DONE_T','R_DONE_B')
        if not use or p['populate']!='1': continue
        if r[0]=='R': L.append(f'{r} {u[0]} {u[1]} {val(r)*(k if r=="R_CW_DIS" else 1)}')
        elif r[0]=='C' and r!='C_CMP_MID' and r!='C_CMP_A': L.append(f'{r} {u[0]} {u[1]} {val(r)*(k if r=="C_WIN" else 1)}'+(f' IC={vcw0}' if r=='C_WIN' else ''))
        elif r in('D_SET','D_CLR'): L.append(f'{r} {u[1]} {u[0]} D4')
        elif r=='D_LOOP': L.append(f'{r} {u[1]} {u[0]} DZ')
        elif r[:2]=='Q_': L.append(f'B{r} {u[2]} {u[1]} I=V({u[2]},{u[1]})*0.2*(0.5+0.5*tanh(20*(V({u[0]},{u[1]})-1.8)))')   # 2N7002 as a 5 ohm switch at 1.8 V
        elif r.startswith('U_CMP'):
            for o,n,p_,z in ((1,2,3,'a'),(7,6,5,'b')):
                O,M,Pp=u[o-1],u[n-1],u[p_-1]; L.append(f'B{r}{z} {O} 0 I=V({O})*0.02*(0.5-0.5*tanh(2000*(V({Pp},{M})+{off})))')
        elif r=='U_REF': L.append('VREFX refx 0 2.5\nBREF ref25 0 I=(V(ref25)>2.5?(V(ref25)-2.5)*10:0)')
        else: 
            if r[:2] not in('SW','J_'): print('   not modelled:',r)
    L+=['.options reltol=5e-3 method=gear',f'.tran 200u {tstop} UIC','.end']; run('\n'.join(L)); t=vec('time'); return t,vec('v(done)'),vec('v(win)'),vec('v(fault_n)'),vec('v(latch_x)')
at=lambda t,v,x:v[min(range(len(t)),key=lambda j:abs(t[j]-x))]
LV=[33,42,58.8]
for vb in LV:
    for off in (-.009,0,.009):
        W=.12*vb    # battery present, rail rises to 97 %
        rise_=f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}'
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}: before arming DONE (V) is low',at(t,dn,7.9),None,.8); ck(f'{vb} V off {off}: after a normal start DONE (V)',at(t,dn,11),2.0,20)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.5*vb} 20 {.5*vb}','0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}: rail stuck at half: DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>7.5),None,.8); ck(f'{vb} V off {off}: and precharge has stopped (WIN V)',at(t,wi,9),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.001 0 20 0',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}:   was on just before',at(t,dn,9.9),2.0,20); ck(f'{vb} V off {off}: E-stop opened at 10 s: DONE low 20 ms later',at(t,dn,10.02),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.001 0 10.5 0 10.501 5 20 5',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}:   was on just before',at(t,dn,9.9),2.0,20); ck(f'{vb} V off {off}: E-stop closed again WITHOUT disarming: DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>10.1),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 10 0 10.0001 5 10.001 5 10.0011 0 20 0',12,off=off)
        ck(f'{vb} V off {off}:   was on just before',at(t,dn,9.9),2.0,20); ck(f'{vb} V off {off}: 1 ms over-current pulse latches off (DONE max after)',max(dn[j] for j in range(len(t)) if t[j]>10.1),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}: after start, DONE (V) must not exceed the switch chip limit of 20',max(dn),None,20)
for vb in LV:
    rise_=f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}'; half=f'0 0 8 0 8.03 {.5*vb} 20 {.5*vb}'
    for v5 in (4.9,5.3):
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',half,'0 0 20 0',9,v5=v5); ck(f'{vb} V, 5 V rail {v5}: WIN level while precharging (V; switch chip needs 2.0)',at(t,wi,8.02),2.0*1.25)
    for wait,v0 in ((20,5.1*(1-math.exp(-2))),(40,5.1*(1-math.exp(-4)))):     # capacitor voltage after that wait from empty
        t,dn,wi,fa,lx=logic(vb,'0 0 0.02 0 0.03 5 20 5','0 5 20 5',half,'0 0 20 0',1,vcw0=v0); w=sum(t[j]-t[j-1] for j in range(1,len(t)) if wi[j]>1.0); print(f'   {vb} V: armed {wait} s after power-on, precharge window {w*1e3:.0f} ms (63 ms needed for 4 mF)')
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.5 29.2 20 29.2','0 0 20 0',12,sag='0 36 9 36 9.5 30 20 30'); ck('started at 36 V, battery sags to 30 V: was on',at(t,dn,8.9),2.0,20); ck('   and stays on at 30 V',at(t,dn,11.5),2.0,20)
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.5 24 20 24','0 0 20 0',12,sag='0 36 9 36 9.5 24.9 20 24.9'); ck('started at 36 V, battery sags to 24.9 V: was on',at(t,dn,8.9),2.0,20); ck('   and turns off',at(t,dn,11.5),None,.8)
t,dn,*_=logic(30,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 29.1 20 29.1','0 0 20 0',12); print('   a fresh start at 30 V is',('accepted' if at(t,dn,11)>2 else 'refused (by design: the start level is above the stay-on level)'))
t,dn,*_=logic(25,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 24 20 24','0 0 20 0',12); ck('25 V battery (below cutoff): DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>7.5),None,.8)
t,dn,*_=logic(66,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 64 20 64','0 0 20 0',12); ck('66 V battery (above over-voltage): DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>7.5),None,.8)
print('RESULT',('all cases pass' if not bad else f'{bad} FAILED'))
sys.exit(bool(bad))
