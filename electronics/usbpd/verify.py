#!/usr/bin/env python3
"""Recompute the usbpd accessory (the pdn2 USB-C PD section on its own board) from parts.csv. Run: python3 verify.py  (needs KiCad's pcbnew). Exit code 1 if any check fails.

Datasheet numbers sit next to each check. A check that depends on an unmeasured value says so in its name."""
import csv, math, os, re, sys, itertools
import pcbnew
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__))
rd=lambda f:list(csv.DictReader(open(f'{HERE}/{f}')))
parts=rd('parts.csv'); nets=rd('netlist.csv'); P={p['ref']:p for p in parts}
bad=0; opens=[]
def openitem(t): opens.append(t); print('OPEN '+t)
def ck(name,v,lo=None,hi=None):
    global bad
    ok=math.isfinite(v) and (lo is None or v>=lo) and (hi is None or v<=hi)
    bad+=not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {v:.4g}"+(f"  [{lo if lo is not None else ''} .. {hi if hi is not None else ''}]"))
def flag(name,cond,detail=''):
    global bad
    bad+=not cond; print(f"{'ok  ' if cond else 'FAIL'} {name} {detail}")
def val(ref):
    s=P[ref]['value'].replace('ohm','').replace(',','')
    m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',s); x=float(m[1])
    return x*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]
R=val; C=val
TOL=0.01
def lohi(f,*rs):
    """range of f over +/-1% resistors"""
    v=[f(*[r*(1+s*TOL) for r,s in zip(rs,sg)]) for sg in itertools.product((-1,1),repeat=len(rs))]
    return min(v),max(v)
# ---------- 1 structure
ref_pads={}
for n in nets: ref_pads.setdefault(n['ref'],{})[n['pad']]=n['net']
for p in parts:
    lib,nm=p['footprint'].split(':'); d=f'{HERE}/lib.pretty' if lib=='board' else f'/usr/share/kicad/footprints/{lib}.pretty'
    f=pcbnew.FootprintLoad(d,nm)
    if not f: flag('footprint',False,p['ref']+' '+p['footprint']); continue
    real={q.GetNumber() for q in f.Pads()}   # '' = unplated holes or nothing else
    bad_un=[1 for q in f.Pads() if not q.GetNumber() and q.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH and q.IsOnLayer(pcbnew.F_Cu)]
    if bad_un: flag('unnumbered pad that is not a hole',False,p['ref'])
G = LG = 'GND'
print('-- usbpd: 12 V input from the pdn2 12V EXT outlet')
# Interface (layout/pdn2/ext_outlet.py): 11.5 to 12.9 V; TPS2597 limit 4.34 to 5.17 A (R_USBC_ILM 1.2 kOhm), nominal 4.79 A.
VIN_LO, VIN_HI = 11.5, 12.9
ILIM_LO, ILIM_NOM, ILIM_HI = 4.34, 4.79, 5.17
RDS_HOT = .0095*1.5                       # AO4407A 9.5 mOhm at -10 V; x1.5 at a 100 C junction
jin=ref_pads['J_IN']; q=ref_pads['Q_IN_RP']
flag('input: XT30PW-M male plug (mates the pdn2 XT30PW-F outlet), plus on pad 1, minus on ground, pegs unconnected',
     P['J_IN']['mpn']=='XT30PW-M30.G.Y' and jin=={'1':'+12V_IN','2':G,'MP':''})
flag('input: P-MOSFET drain on the plug, source on the PD rail, gate held at ground (reversed plug: body diode blocks, gate off)',
     all(q[k]=='+12V_IN' for k in '5678') and all(q[k]=='+12V_USBC' for k in '123') and q['4']=='IN_GATE'
     and ref_pads['R_IN_G']=={'1':'IN_GATE','2':G} and {x for x,d in ref_pads.items() if '+12V_IN' in d.values()}=={'J_IN','Q_IN_RP'})
ck('input switch |Vgs| at the highest input +3 % (V; AO4407A 25 V max)',VIN_HI*1.03,None,25)
ck('input switch |Vds| with the plug reversed (V; AO4407A 30 V)',VIN_HI*1.03,None,30)
ck('input switch loss at the highest outlet limit, hot (W; SOIC-8 on a pour, about 1 W)',ILIM_HI**2*RDS_HOT,None,1)
ck('XT30 contact rating over the highest outlet limit (x; Amass 15 A)',15/ILIM_HI,2)
flag('input bulk: one 220 uF 35 V polymer from the PD rail to ground',ref_pads['C_IN_BULK']=={'1':'+12V_USBC','2':G} and P['C_IN_BULK']['mpn']=='MA35V220M8X9')
# Hot plug onto the live outlet: the TPS2597 fast-trips at 2 x ILIM (170-240 %) within 550 ns, restarts in current limit
# and charges the input at ILIM. Half of C V^2 is lost in the eFuse while it charges.
CIN=C('C_IN_BULK')*1.2+sum(C(x)*1.1 for x,d in ref_pads.items() if x.startswith('C_PD') and set(d.values())=={'+12V_USBC',G})
print(f'   input capacitance, high corner {CIN*1e6:.0f} uF')
ck('hot plug: input charge time at the lowest outlet limit (ms; well under the eFuse thermal retry of 110 ms)',CIN*VIN_HI/ILIM_LO*1e3,None,10)
ck('hot plug: energy in the pdn2 eFuse while charging (mJ; half of C V^2)',.5*CIN*VIN_HI**2*1e3,None,50)
# Converter input stability (Middlebrook): filter impedance from about 0.5 uH of plug and cable against the negative input resistance.
Z0=math.sqrt(.5e-6/CIN); RNEG=VIN_LO**2/(ILIM_HI*VIN_HI)
ck('input filter impedance under the converter negative resistance (x; at least 10)',RNEG/Z0,10)
print('-- usbpd: 3.3 V supply, MCU and PROG port')
flag('MCU supply is the OR of the PD rail and the PROG VBUS through one dual Schottky; the PROG VBUS reaches nothing else',
     ref_pads['D_PWR']=={'1':'+12V_USBC','2':'PROG_VBUS','3':'VIN_3V3'}
     and {x for x,d in ref_pads.items() if 'PROG_VBUS' in d.values()}=={'J_PROG','D_PWR','U_PROG_ESD'})
jp=ref_pads['J_PROG']
flag('PROG port is a sink: 5.1 k Rd on CC1 and CC2, D+/D- to IO19/IO18, ESD on D+, D- and VBUS, SBU open',
     ref_pads['R_PROG_CC1']=={'1':'PROG_CC1','2':G} and ref_pads['R_PROG_CC2']=={'1':'PROG_CC2','2':G}
     and abs(R('R_PROG_CC1')-5100)<1 and abs(R('R_PROG_CC2')-5100)<1 and jp['A5']=='PROG_CC1' and jp['B5']=='PROG_CC2'
     and jp['A6']==jp['B6']==ref_pads['U_MCU']['27']=='USB_DP' and jp['A7']==jp['B7']==ref_pads['U_MCU']['26']=='USB_DN'
     and ref_pads['U_PROG_ESD']=={'1':'USB_DP','2':G,'3':'USB_DN','4':'USB_DN','5':'PROG_VBUS','6':'USB_DP'}
     and not jp['A8'] and not jp['B8'])
u=ref_pads['U_3V3']
flag('buck: TPS560430X, EN tied to VIN, 100 nF bootstrap CB to SW, inductor to +3V3, divider to FB',
     u=={'1':'3V3_CB','2':G,'3':'3V3_FB','4':'VIN_3V3','5':'VIN_3V3','6':'3V3_SW'} and ref_pads['C_3V3_CB']=={'1':'3V3_CB','2':'3V3_SW'}
     and ref_pads['L_3V3']=={'1':'3V3_SW','2':'+3V3'} and ref_pads['R_3V3_FBT']=={'1':'+3V3','2':'3V3_FB'} and ref_pads['R_3V3_FBB']=={'1':'3V3_FB','2':G})
VREF=(.985,1.015)        # TPS560430 SLVSE22B 7.5: 1.0 V +-1.5 % over temperature
vo=[VREF[0]*(1+R('R_3V3_FBT')*(1-TOL)/(R('R_3V3_FBB')*(1+TOL))),VREF[1]*(1+R('R_3V3_FBT')*(1+TOL)/(R('R_3V3_FBB')*(1-TOL)))]
ck('3.3 V rail, lowest (V; ESP32-C3 3.0 to 3.6)',vo[0],3.0); ck('3.3 V rail, highest (V)',vo[1],None,3.6)
ck('buck input from the PROG VBUS alone, lowest (V; 4.75 V less 0.5 V diode, against 4 V and Vout/98 %)',4.75-.5,max(4.0,vo[1]/.98))
DIL=vo[1]*(VIN_HI-vo[1])/(VIN_HI*10e-6*.8*1.1e6*.9)        # 10 uH -20 %, 1.1 MHz -10 %
ck('buck inductor ripple at the highest input (A; TPS560430 guide 20-60 % of 0.6 A)',DIL,.12,.36)
I3=.028+.010+.0005+2*vo[1]/4700+3*vo[1]/10e3
ck('3.3 V load with the radio off (A; 160 MHz 28 mA + flash 10 mA + comparator + pull-ups; buck 0.6 A)',I3,None,.3)
ck('LDO alternative: loss from the highest input (W; above 0.3 W, hence the buck)',(VIN_HI-3.3)*I3,.3)
mcu=ref_pads['U_MCU']
flag('MCU straps: GPIO2, GPIO8 and GPIO9 pulled up (SPI boot; USB download without a button), EN RC 10 k / 1 uF',
     mcu['5']=='MCU_IO2' and mcu['22']=='MCU_IO8' and mcu['23']=='MCU_IO9' and mcu['8']=='MCU_EN'
     and all(ref_pads[r]=={'1':'+3V3','2':n} for r,n in (('R_MCU_IO2','MCU_IO2'),('R_MCU_IO8','MCU_IO8'),('R_MCU_IO9','MCU_IO9'),('R_MCU_EN','MCU_EN')))
     and ref_pads['C_MCU_EN']=={'1':'MCU_EN','2':G} and abs(R('R_MCU_EN')*C('C_MCU_EN')-.01)<1e-4)
flag('MCU pins: IO4 SDA, IO5 SCL, IO6 heartbeat, IO7 port-2 enable; I2C pull-ups 4.7 k to 3.3 V',
     (mcu['18'],mcu['19'],mcu['20'],mcu['21'])==('I2C_SDA','I2C_SCL','USB_HB','PDN_PD2_EN')
     and ref_pads['R_I2C_SDA']=={'1':'+3V3','2':'I2C_SDA'} and ref_pads['R_I2C_SCL']=={'1':'+3V3','2':'I2C_SCL'})
ck('I2C 30-70 % rise at 100 kHz, 4.7 k and 100 pF (ns; 1000 allowed)',.8473*4700*1.01*100e-12*1e9,None,1000)
ck('heartbeat high level (V; ESP32-C3 VOH >= 0.8 VDD) covers the pump model 3.15 V less margin',.8*vo[0],2.55)
bus=lambda net: {q for q,d in ref_pads.items() if net in d.values()}
for signal in ('SDA','SCL'):
    flag(f'{signal}: the bus reaches only the MCU, its pull-up and the two chip pass transistors',
         bus(f'I2C_{signal}')=={'U_MCU',f'R_I2C_{signal}',f'Q_PD1_{signal}',f'Q_PD2_{signal}'})
BUDGET=[]
def budget(name,w,limit=None):
    limit=SURE if limit is None else limit
    print(f"   {'fits' if w<=limit else 'OVER'} {name}: {w:.1f} W against {limit:.1f} W")
    if w>limit: BUDGET.append((name,w,limit))

print("-- usbpd: USB-C PD ports (from pdn2)")
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']
    o='2' if k=='1' else '1'; od=ref_pads[f'U_PDN_PD_{o}']
    flag(f'USB-C port {k}: power-share input is driven by the other port attach output, with one pull-up to this chip VCC',pd['20']==f'PDN_PD{k}_PS'==od['8'] and ref_pads[f'R_PD{k}_PS']=={'1':pd['18'],'2':pd['20']} and sorted(q for q,d in ref_pads.items() if f'PDN_PD{k}_PS' in d.values())==sorted(['U_PDN_PD_1','U_PDN_PD_2',f'R_PD{k}_PS']))
    flag(f'USB-C port {k}: power return and shell use the board ground',pd['1']=='+12V_USBC' and pd['2']==LG and pd['17']==LG and jc['S1']==jc['A1']==jc['B1']==jc['A12']==jc['B12']==LG)
    flag(f'F05: USB-C port {k}: the shunt is on the positive wire and drives the chip sense pins through the amplifier; no shunt in any ground',ref_pads[f'R_PD{k}_CS']=={'1':pd['3'],'2':jc['A4'],'3':f'PDN_PD{k}_SP','4':f'PDN_PD{k}_SN'} and ref_pads[f'U_PD{k}_AMP']=={'1':'','2':f'PDN_PD{k}_SP','3':f'PDN_PD{k}_SN','4':LG,'5':pd['18'],'6':LG,'7':LG,'8':f'PDN_PD{k}_AMP'} and pd['22']==f'PDN_PD{k}_ISP' and pd['21']==f'PDN_PD{k}_ISN' and ref_pads[f'R_PD{k}_AT']=={'1':f'PDN_PD{k}_AMP','2':pd['22']} and ref_pads[f'R_PD{k}_AB']=={'1':pd['22'],'2':LG} and ref_pads[f'R_PD{k}_AN']=={'1':pd['21'],'2':LG} and pd['18'] in ref_pads[f'C_PD{k}_AMP'].values() and all(ref_pads[f'R_PD{k}_CS'][q]!=LG for q in'12'))
ck('USB-C chip input, highest (V; 4.8 to 36)',VIN_HI,4.8,36); ck('USB-C chip input, lowest after the input switch (V; 4.8 to 36)',VIN_LO-ILIM_HI*RDS_HOT,4.8,36)
flag('USB-C temperature comparators can independently pull the heartbeat node low, which opens every CC line',
     P['U_USB_TEMP']['mpn']=='LM2903BIDR'
     and ref_pads['U_USB_TEMP']=={'1':'USB_TEMP_OK_1','2':'USB_TEMP_TRIP',
                                '3':'USB_TEMP_1','4':G,'5':'USB_TEMP_2',
                                '6':'USB_TEMP_TRIP','7':'USB_TEMP_OK_2','8':'+3V3'}
     and ref_pads['D_USB_TEMP']=={'1':'USB_TEMP_OK_1','2':'USB_TEMP_OK_2','3':'USB_ALIVE'})
flag('USB-C temperature comparators have a shared trip reference',
     ref_pads['R_USB_TEMP_REF_T']=={'1':'+3V3','2':'USB_TEMP_TRIP'}
     and ref_pads['R_USB_TEMP_REF_B']=={'1':'USB_TEMP_TRIP','2':G})
usb_temp_supply=3.3   # ratiometric: dividers, hysteresis and pull-ups share +3V3, so the trip does not depend on it
usb_temp_trip=usb_temp_supply*R('R_USB_TEMP_REF_B')/(R('R_USB_TEMP_REF_B')+R('R_USB_TEMP_REF_T'))
for k in (1,2):
    sense,ok=f'USB_TEMP_{k}',f'USB_TEMP_OK_{k}'
    flag(f'USB-C port {k}: NTC to ground and positive feedback on its own channel',
         ref_pads[f'RT_USB_{k}']=={'1':sense,'2':G}
         and ref_pads[f'R_USB_TEMP_T_{k}']=={'1':'+3V3','2':sense}
         and ref_pads[f'R_USB_TEMP_H_{k}']=={'1':ok,'2':sense}
         and ref_pads[f'R_USB_TEMP_PU_{k}']=={'1':'+3V3','2':ok})
    # Murata gives B25/85 = 3434 K. Use the pull-up resistor in
    # series with the feedback resistor when the collector is open.
    source=(usb_temp_supply-usb_temp_trip)/R(f'R_USB_TEMP_T_{k}')
    heat_res=usb_temp_trip/(source+(usb_temp_supply-usb_temp_trip)/(R(f'R_USB_TEMP_H_{k}')+R(f'R_USB_TEMP_PU_{k}')))
    cool_res=usb_temp_trip/(source+(.1-usb_temp_trip)/R(f'R_USB_TEMP_H_{k}'))
    def ntc_temp(resistance):
        return 1/(1/298.15+math.log(resistance/R(f'RT_USB_{k}'))/3434)-273.15
    ck(f'USB-C port {k}: nominal thermistor trip (C)',ntc_temp(heat_res),94,96)
    ck(f'USB-C port {k}: nominal thermistor hysteresis (C)',ntc_temp(heat_res)-ntc_temp(cool_res),3,5)
openitem('measure each USB-C thermistor response against converter junction temperature on the installed plate')
# --- D28: offers are read from usb_settings.csv. They may never exceed what the branch always delivers.
REG={int(x['register'],16):int(x['value'],16) for x in rd('usb_settings.csv')}
flag('settings: clock-on is the first write; no register is listed twice',rd('usb_settings.csv')[0]['register']=='0x39' and len(REG)==len(rd('usb_settings.csv')))
flag('settings: chip 1 moves to 0x62; power share on GPIO1, attach output on GPIO2; direct VBUS control stays off',REG.get(0x1E)==2 and REG.get(0x1F)==0x14 and 0x19 not in REG)
PD=[('fixed',5.0,REG[3]*.02)]
for k in range(2,8):
    b=3*(k-2)+4
    if REG[0]>>(k-2)&1: PD.append(('pps',REG[b+1]/10,REG[b+2]*.05,REG[b]/10) if REG[1]>>(k-2)&1 else ('fixed',REG[b]/10,REG[b+2]*.02))
print('   offers, one port alone:',[(x[0],x[1],round(x[2],2),round(x[1]*x[2],1)) for x in PD])
def pps_err(i):          # highest real current over the set current: chip (MPQ4242B p9: 1 mV at 1 A, 2.5 mV at 3 A), shunt 0.5 % + 50 ppm/K x 60 K, amplifier 25 uV + 0.25 uV/K x 60 K, 0.2 % gain, divider 2 x 0.1 %
    if 'U_PD1_AMP' not in P: return 9.
    b=1+(1+1.5*(i-1)/2)/(10*i); g=20*R('R_PD1_AB')/(R('R_PD1_AT')+R('R_PD1_AB'))
    return b*(1+.005+.003+.002+.002*R('R_PD1_AT')/(R('R_PD1_AT')+R('R_PD1_AB'))+40e-6/(i*.01))/g
LIMERR=max(pps_err(REG[0x20]*.5/x[1]) for x in PD if x[0]=='pps'); print(f'   F05: highest real current over the set current in PPS: {(LIMERR-1)*100:.1f} % (both ports in use); reading is set {(20*R("R_PD1_AB")/(R("R_PD1_AT")+R("R_PD1_AB"))-1)*100:.1f} % high on purpose')
LOW3=2.85*(1-.005-.003-.002-.0019-.0013)/(20*R('R_PD1_AB')/(R('R_PD1_AT')+R('R_PD1_AB'))); ck('F05: lowest real limit on a 3 A offer (A; 10 % under is our allowance, the chip alone gives 2.85)',LOW3,2.7)
openitem('F05: the chip sense-pin input current is not in its data sheet; 9.5 ohm of source resistance on both pins is meant to cancel it. Also the 3 A offer may stop at about 2.75 A with the lowest tolerances. Bench test both')
openitem('F05: a shorted shunt reads zero. Then only the 12V EXT outlet limit (5.17 A) and the chip peak limits hold. A ground short or a second ground cable no longer affects the reading')
SURE=ILIM_LO*(VIN_LO-ILIM_LO*RDS_HOT)*.90     # lowest outlet limit, lowest outlet voltage, hot input switch, 90 % (datasheet p13: about 94 %)
print(f'   12V EXT always delivers {SURE:.1f} W to the ports (while the pdn2 shed allows the outlet)')
ALONE=max(x[1]*x[2] for x in PD if x[0]=='fixed'); ALONE_PPS=max(x[1]*x[2] for x in PD if x[0]=='pps')*LIMERR
TYPEC=7.5
ck('J7: one port alone (W): the promised 45',ALONE,45); ck('J7: both ports, each (W): the promised 23.5, now 24',REG[0x20]*.5,23.5)
budget('one port alone, largest fixed offer plus the other port just plugged in (W)',ALONE+TYPEC)
budget('one port alone, largest PPS offer at its limit error (W)',ALONE_PPS)
SNOM=ILIM_NOM*(12-ILIM_NOM*RDS_HOT)*.90; budget('P13: 48 W PPS plus a device just plugged into the other port (W), typical parts, 90 % efficient',max(x[1]*x[2] for x in PD if x[0]=='pps')+TYPEC,SNOM)
PSW=REG[0x20]*.5; budget('both ports: two shared offers, with PPS limit error (W)',2*PSW*LIMERR)
flag('every reduced-power mode is no larger than the shared offer',all(REG[r]<=REG[0x20] for r in (0x23,0x25,0x27,0x29)) and all(REG[r]==REG[0x21] for r in (0x24,0x26,0x28,0x2A)))
_fx=sorted((x[1],x[1]*x[2]) for x in PD if x[0]=='fixed'); flag('P05: no fixed voltage offers more power than a higher one',all(a[1]<=b[1]+1e-9 for a,b in zip(_fx,_fx[1:])),str(_fx))
flag('P05: 5, 9, 12 and 15 V each offer the full 3 A, and 20 V at least 2.24 A, as before',all(any(x[0]=='fixed' and x[1]==v_ and x[2]>=a_-1e-9 for x in PD) for v_,a_ in((5,3),(9,3),(12,3),(15,3),(20,2.24))))
flag('P05: every port power is a whole number of watts: alone (20 V offer rounded down) 45, shared as set',int(_fx[-1][1])==45 and (REG[0x20]*.5).is_integer())
flag('P13: the 45 W list has the required 3.3 to 16 V 3 A programmable range',('pps',16.0,3.0,3.3) in [(x[0],x[1],round(x[2],2),x[3]) for x in PD if x[0]=='pps'])
flag('P13: the 21 V programmable range offers 45 W / 20 V rounded down to 50 mA',any(x[0]=='pps' and x[1]==21.0 and abs(x[2]-int(45/20/.05+1e-9)*.05)<1e-9 for x in PD))
flag('P03: the USB-C connector rating is above the highest port voltage, 21 V + 5 %',all(P[f'J_PDN_USBC_PD_{k}']['mpn']=='USB4105-GF-A' for k in '12'))   # GCT specification USB4105 rev A3 27/02/23: 48 V DC, 5 A on VBUS
openitem('P03: GCT rates the USB4105 at 48 V DC in its specification (A3, 27/02/23); its 2019 drawing on the seller page says 20 V. Ask GCT which one covers the stocked lot')
openitem('P05: the chip counts fixed current in 20 mA, so 20 V is 2.26 A (45.2 W); the USB rule for exactly 45 W is 2.25 A. How the chip reports its power rating is not in its sheet. Read the whole list on the wire')
openitem('P13: with both ports in use the chip works out programmable current from the highest voltage of the range (9 V range 2.18 A); the USB rule says watts / 9 (2.65 A). The chip maker states a PD 3.1 test pass. The list follows PD 3.1 (3.3 V lowest); PD 3.2 says 5 V and adds another mode. Check on the wire')
flag('each port current is at most 3 A (no marked cable needed)',all(x[2]<=3.0001 for x in PD))
#openitem(f'below v8.6: {PSW:g} W per port with both in use and {ALONE:g} W alone; v8.6 stated 60 to 65 W per port, fed by one 116 W supply (58 W each, both in use)')
#openitem('below v8.6: old fast-charge wires (QC, FCP) are open here')
flag('heartbeat pump: one output through C_USB_HB, two diodes, 47 nF, 1M',ref_pads['C_USB_HB']=={'1':'USB_HB','2':'USB_PUMP'} and ref_pads['D_USB_P1']=={'1':'USB_PUMP','2':LG} and ref_pads['D_USB_P2']=={'1':'USB_ALIVE','2':'USB_PUMP'} and ref_pads['C_USB_ALIVE']=={'1':'USB_ALIVE','2':LG} and ref_pads['R_USB_ALIVE']=={'1':'USB_ALIVE','2':LG})
flag('nothing else drives the heartbeat nets; the thermal shed may only pull USB_ALIVE low',sorted(q for q,d in ref_pads.items() if 'USB_ALIVE' in d.values())==['C_USB_ALIVE','D_USB_P2','D_USB_TEMP','Q_USB_CC1','R_USB_ALIVE'] and sorted(q for q,d in ref_pads.items() if 'USB_HB' in d.values())==['C_USB_HB','U_MCU'])
RC=lambda t:R('R_USB_ALIVE')*(.99 if t<0 else 1.01)*C('C_USB_ALIVE')*(1+t)
VTHLO,VTHHI=.65,1.70  # BSS138 C7420339 sheet: 0.8 to 1.6 V at 25 C; 0.15 V less hot and 0.1 V more cold are our allowances
VP=3.15-2*.55; VPH=3.45-2*.30        # 1N4148 at a few uA: 0.30 to 0.55 V
BEAT=.005; ck('heartbeat every 5 ms: lowest gate voltage (V)',VP*math.exp(-BEAT/RC(-.10)),VTHHI)
off=RC(.10)*math.log(VPH/VTHLO); ck('heartbeat stops: switches open after, at worst (ms)',off*1e3,None,85)
ck('settings lost: one interval + switches open + 5 ms, under the 100 ms attach delay (ms; datasheet p11)',off*1e3+BEAT*1e3+5,None,100)
for k in '12':
    pd=ref_pads[f'U_PDN_PD_{k}']; jc=ref_pads[f'J_PDN_USBC_PD_{k}']; v=pd['18']
    flag(f'F04: USB-C port {k}: each CC line reaches the plug only through two transistors with joined sources, gates on USB_CCG',all(ref_pads[f'Q_PD{k}_CC{c}']=={'1':f'PDN_PD{k}_CC{c}M','2':'USB_CCG','3':f'PDN_PD{k}_CC{c}','4':f'PDN_PD{k}_CC{c}M','5':'USB_CCG','6':f'PDN_PD{k}_CC{c}S'} and pd['7' if c=='1' else '4']==f'PDN_PD{k}_CC{c}' and ref_pads[f'R_PD{k}_CC{c}']=={'1':f'PDN_PD{k}_CC{c}S','2':f'PDN_PD{k}_CC{c}C'} and sorted(q for q,d in ref_pads.items() if f'PDN_PD{k}_CC{c}M' in d.values())==[f'Q_PD{k}_CC{c}'] for c in '12') and not {pd['7'],pd['4']}&set(jc.values()))
    flag(f'USB-C port {k}: I2C reaches the chip only through its own pass transistors, gated by its own supply',all(ref_pads[f'Q_PD{k}_{x}']=={'1':v,'2':pd[p],'3':f'I2C_{x}'} for x,p in (('SDA','9'),('SCL','10'))) and all(d=={'1':pd[p],'2':LG} and R(f'R_PD{k}_{x}')>=47e3 for x,p in (('SDA','9'),('SCL','10')) for d in [ref_pads[f'R_PD{k}_{x}']]))
    flag(f'USB-C port {k}: old-charger wires are open, so no fast-charge request can raise the voltage',not any(jc[x] for x in('A6','B6','A7','B7')) and not pd['5'] and not pd['6'])
flag('chip 2 starts disabled and only the MCU (IO7) can enable it; chip 1 is always enabled but has no CC',ref_pads['U_PDN_PD_2']['13']=='PDN_PD2_EN' and ref_pads['R_PD2_EN']=={'1':'PDN_PD2_EN','2':LG} and ref_pads['U_PDN_PD_1']['13']=='' and sorted(q for q,d in ref_pads.items() if 'PDN_PD2_EN' in d.values())==['R_PD2_EN','U_MCU','U_PDN_PD_2'])
ck('chip 2 enable held low at power-up by 10k against the chip pull-up, 9 uA (V; turns on at 1.25)',9e-6*R('R_PD2_EN'),None,1.2)
openitem('firmware (FIRMWARE.md) must confirm one telltale register per chip before each heartbeat edge (every 5 ms; about 0.4 ms of I2C per chip at 100 kHz) and read all registers in turn; a check cannot see firmware')
flag('F04: heartbeat lost opens all CC lines: ALIVE low -> CCOFF high -> CC gates shorted to ground',ref_pads['Q_USB_CC1']=={'1':'USB_ALIVE','2':LG,'3':'USB_CCOFF'} and ref_pads['Q_USB_CC2']=={'1':'USB_CCOFF','2':LG,'3':'USB_CCG'} and ref_pads['R_USB_CCOFF']=={'1':'+12V_USBC','2':'USB_CCOFF'} and ref_pads['R_USB_CCG']=={'1':'+12V_USBC','2':'USB_CCG'} and {q for q,d in ref_pads.items() if 'USB_CCG' in d.values()}=={'Q_USB_CC2','R_USB_CCG'}|{f'Q_PD{k}_CC{c}' for k in'12' for c in'12'})
OVP=21*1.17; VDS=60 if all(P[f'Q_PD{k}_CC{c}']['mpn']=='2N7002DW-7-F' for k in'12' for c in'12') else 5.5
ck('F04: CC pin shorted to VBUS at over-voltage trip (V) against the transistor rating',OVP,None,VDS*.6)
ck('F04: gate to source at that short, gates off or on (V; limit 20)',max(13.2,0.6+0.6),None,20)
ck('F04: chip CC pin with the gate on, shorted to VBUS: gate - threshold (V; chip pin limit 24)',13.2-.8,None,24)
ck('F04: VCONN room: gate over CC at 5 V, lowest 12 V input (V; transistor resistance stated at 5 V)',VIN_LO-5,5)
ck('F04: capacitance on each CC line at the plug (pF; USB-C allows 200 to 600; transistor 11 pF output and 22 pF input each, listing)',470*1.1+2*33,200,600)
openitem('CC capacitance includes typical transistor values only and no chip pin value; CC, VCONN and the PPS current limit are bench tests')
openitem('guesses, not datasheet facts: chip 2 address change is instant; a chip with EN low stays off the I2C bus; the enable pin low keeps or clears registers; BSS138 limits when hot and cold')
openitem('D47: MPQ4242B stock is 100 (2026-12-05). See the parts availability audit for the sourcing constraints')
# Thermal trip path: LM2903B output low (0.4 V max at 4 mA; the pump gives microamps) plus a BAT54A at microamps (about 0.25 V)
ck('thermal trip: USB_ALIVE held below the lowest CC1 switch threshold (V)',.4+.25,None,VTHLO)
openitem('thermal trip pull-down has no margin when the 4 mA comparator limit and the hot threshold allowance are stacked; force a trip on the bench and confirm USB_ALIVE stays under 0.5 V')
for name,w,limit in BUDGET:
    openitem(f'D90 against the 4.3 A 12V EXT outlet: {name} needs {w:.1f} W, the outlet always gives {limit:.1f} W; the eFuse current-limits and the ports may restart (no damage). Amend the offers (D90) or accept')
openitem('usbpd heat: the PD stages keep their pdn2 rear thermal windows; the mounting plate and its interface are not modelled here')
print(f'RESULT',('checks pass' if not bad else f'{bad} FAILED'),f'; {len(opens)} OPEN items not proven')
sys.exit(bool(bad))
