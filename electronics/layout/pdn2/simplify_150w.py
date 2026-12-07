"""2026-12-07 circuit simplification of board 2 (150 W): edits pdn2/parts.csv and pdn2/netlist.csv in place.
The previous records are kept in pdn2/superseded/before-simplify-2026-12-07/; the removed rows are also written
there as removed-parts.csv and removed-netlist.csv. Reasons are in pdn2/CHANGES.md (2026-12-07). Run once."""
import csv
from pathlib import Path
P2 = Path(__file__).resolve().parents[2]/'pdn2'
OLD = P2/'superseded/before-simplify-2026-12-07'
parts = list(csv.DictReader(open(OLD/'parts.csv'))); PF = list(parts[0])
nets = list(csv.DictReader(open(OLD/'netlist.csv'))); NF = list(nets[0])

REMOVE = ('U_BRAKE_SHED R_BRAKE_T R_BRAKE_B_HI R_BRAKE_B R_BRAKE_RT R_BRAKE_RB R_BRAKE_H C_BRAKE '   # 1 brake shed
          'R_SHED_REF R_SHED_GND R_SHED_HYS R_SHED_PU D_USB_SHED '                                   # 2 comparator thermal shed
          'Q_OVP R_OVP_CS R_OVP_UV_T R_OVP_UV_B R_OVP_FAULT_PU').split()                             # 3 LTC4368 extras
RENAME = {'U_USB_CUT':'U_OV_CMP', 'C_USB_CUT':'C_OV_CMP'}
R0603, C0603, C0805, R0805 = ('Resistor_SMD:R_0603_1608Metric','Capacitor_SMD:C_0603_1608Metric',
                              'Capacitor_SMD:C_0805_2012Metric','Resistor_SMD:R_0805_2012Metric')
# ref: (value, mpn, lcsc, footprint, class, note); None keeps the field
CHANGE = {
 'L_BUCK':('6.8uH 40A','MTP2915-6R8MC','C881788','board:IND_MTP2915','Extended','6.8 µH ±20 %; 2.0 mOhm max; typical 20 % drop at 40 A and 25 C (about 31 A hot, estimate); 28 x 27 x 16 mm; pin 3 has no net'),
 'R_BUCK_RT':('39kohm 1%','0603WAF3902T5E','C23153',R0603,'Basic','with R_BUCK_RT_2 in series: 41.7 kOhm, 239.8 kHz'),
 'R_BUCK_ILIM':('665ohm 0.1% 25ppm/K','RT0603BRD07665RL','C861514',R0603,'Extended','Valley limit for 12.5 A minimum average at 30 V and 239.8 kHz'),
 'Q_BUCK_LS':('BSC070N10NS5 100V','BSC070N10NS5','C534364',None,'Extended','one MOSFET type on the board (buck high and low side, output disconnect)'),
 'Q_OVP_FWD':('BSC070N10NS5 100V','BSC070N10NS5','C534364',None,'Extended','Output disconnect: opens on raw-rail overvoltage, enable or the temperature cutoff'),
 'R_BUCK_HG':('0ohm','0603WAF0000T5E','C21189',R0603,'Basic','0 Ohm link; the pad stays for tuning switch-node ringing at bring-up'),
 'C_BUCK_COMP_P':('1nF 50V X7R','CL10B102KB8NNNC','C1588',C0603,'Basic','high-frequency pole; loop margin unchanged with X7R tolerance (CHANGES.md)'),
 'C_BUCK_VIN':('100nF 100V X7R','CL21B104KCFNNNE','C28233',C0805,'Basic',None),
 'C_BUCK_HOT':('100nF 100V X7R','CL21B104KCFNNNE','C28233',C0805,'Basic',None),
 'C_OVP_IN':('100nF 100V X7R','CL21B104KCFNNNE','C28233',C0805,'Basic','TPS48111 VS bypass'),
 'D_RAW_CLAMP':('MBRB20100CT 100V','MBRB20100CT','C7502751',None,'Extended','Returns raw-rail LC overshoot to the input (same TO-263 dual Schottky, stocked maker)'),
 'U_OVP':('TPS48111-Q1 high-side driver','TPS48111LQDGXRQ1','C17558994','board:VSSOP-19_DGX0019A','Extended','Output disconnect driver (same type as the motor core): INP from the overvoltage comparator, EN from BUCK_EN; current sense, timer, diode and pre-charge driver unused'),
 'R_OVP_OV_T':('150kohm 1%','0805W8F1503T5E','C17470',R0805,'Basic','150 V working voltage: sees the raw rail in a welded-switch fault'),
 'R_OVP_OV_B':('28kohm 0.1%','RT0603BRD0728KL','C705756',R0603,'Extended','same type as R_BUCK_FB_T; overvoltage trip 12.89 V nominal'),
 'R_OVP_SLEW':('1Mohm 1%','0603WAF1004T5E','C22935',R0603,'Basic','PU to gate: sets the output ramp with C_OVP_SLEW'),
 'C_OVP_SLEW':('10nF 50V X7R','0603B103K500NT','C57112',C0603,'Basic','gate to ground through R_OVP_DAMP: about 0.8 V/ms output ramp'),
 'U_OV_CMP':('LM2903B dual comparator',None,None,None,'Extended','Channel 1 opens the output disconnect on raw-rail overvoltage (TPS48111 has no OV input). Channel 2 parked.'),
 'U_USBC_EFUSE':('TPS259827O electronic fuse, 5.9 to 7.7 A, retries','TPS259827ONRGER','C2155761','board:VQFN-24_RGE0024M','Extended','12V EXT outlet: same part as the logic outlet; 220 Ohm limit'),
 'R_USBC_ILM':('220ohm 1%','0603WAF2200T5E','C22962',R0603,'Basic','TPS25982: 1460/220 + 0.11 = 6.75 A nominal, 5.86-7.72 A (row interpolation and 1.75 %)'),
 'R_STOP_REF':('29.4kohm 0.1% 25ppm/K','RT0603BRD0729K4L','C861288',R0603,'Extended','stage-2 cutoff 93.5-103.0 C: between full-load operation at the bay ceiling and the 125 C junction limit (model figures)'),
 'R_VBAT_UV_T':('150kohm 1%','0805W8F1503T5E','C17470',R0805,'Basic','150 V working voltage'),
 'R_VBAT_UV_B':('13kohm 1%','0603WAF1302T5E','C22797',R0603,'Basic','Battery undervoltage divider'),
}
ADD = [  # ref, value, mpn, lcsc, footprint, subsystem, class, note, {pad: (pin_name, net)}
 ('R_BUCK_RT_2','2.7kohm 1%','0603WAF2701T5E','C13167',R0603,'POWER','Basic','series with R_BUCK_RT',{'1':('1','BUCK_RT_LO'),'2':('2','GND')}),
 ('C_OVP_BST','470nF 25V X7R','CL10B474KA8NNNC','C1623',C0603,'POWER','Basic','TPS48111 charge-pump store: over Qg 38 nC + 10 x C_OVP_SLEW',{'1':('1','OVP_BST'),'2':('2','+12V_SUP')}),
 ('R_OVP_DAMP','10ohm 1%','0603WAF100JT5E','C22859',R0603,'POWER','Basic','TI R2: damps the slew capacitor; keeps PD turn-off fast',{'1':('1','OVP_GATE'),'2':('2','OVP_SLEW')}),
 ('R_OVP_INP_PU','10kohm 1%','0603WAF1002T5E','C25804',R0603,'POWER','Basic','INP high from the protection 5 V; the comparator pulls it low on overvoltage',{'1':('1','PROT_5V'),'2':('2','OVP_INP')}),
 ('C_USBC_RTRY','10nF 50V X7R','0603B103K500NT','C57112',C0603,'EXT12','Basic','TPS25982 retry delay, as the logic outlet',{'1':('1','USBC_RTRY'),'2':('2','GND')}),
]
PINS = {   # whole-part pin maps for parts whose wiring changes: pad: (pin_name, net)
 'U_OVP':{'1':('EN/UVLO','BUCK_EN'),'2':('INP_G','GND'),'3':('INP','OVP_INP'),'4':('FLT_T',''),'5':('FLT_I',''),'6':('GND','GND'),
          '7':('IMON','GND'),'8':('IWRN','GND'),'9':('TMR','GND'),'10':('DIODE','GND'),'11':('G',''),'12':('BST','OVP_BST'),
          '13':('SRC','+12V_SUP'),'14':('PD','OVP_GATE'),'15':('PU','OVP_PU'),'17':('CS-','BUCK_RAW'),'18':('CS+','BUCK_RAW'),
          '19':('ISCP','BUCK_RAW'),'20':('VS','BUCK_RAW')},
 'Q_OVP_FWD':{'1':('S','+12V_SUP'),'2':('S','+12V_SUP'),'3':('S','+12V_SUP'),'4':('G','OVP_GATE'),'5':('D','BUCK_RAW')},
 'R_OVP_SLEW':{'1':('1','OVP_PU'),'2':('2','OVP_GATE')},
 'C_OVP_SLEW':{'1':('1','OVP_SLEW'),'2':('2','GND')},
 'U_OV_CMP':{'1':('OUT1','OVP_INP'),'2':('IN1-','OVP_OV'),'3':('IN1+','THERM_STOP_THRESHOLD'),'4':('GND','GND'),
             '5':('IN2+','GND'),'6':('IN2-','THERM_STOP_THRESHOLD'),'7':('OUT2',''),'8':('VCC','PROT_5V')},
 'U_USBC_EFUSE':{**{p:('IN','+12V_SUP') for p in ('1','2','3','16','25')},**{p:('GND','GND') for p in ('4','5','14','26')},
                 '6':('EN','USBC_EN'),'7':('ITIMER',''),'8':('ILIM','USBC_ILM'),'9':('IMON',''),'10':('RETRY_DLY','USBC_RTRY'),
                 '11':('NRETRY','GND'),'12':('LDSTRT','GND'),'13':('PG',''),'15':('dVdt','USBC_DVDT'),
                 **{str(p):('OUT','+12V_EXT') for p in range(17,25)}},
 'R_BUCK_RT':{'1':('1','BUCK_RT'),'2':('2','BUCK_RT_LO')},
 'U_BUCK_TEMP':None,   # pin 3 ALERT: set below
 'U_USB_IOX':None,     # pin 7 (P3): open below
}
for r in RENAME: assert r in {p['ref'] for p in parts}
out=[]
for p in parts:
    if p['ref'] in REMOVE: continue
    p=dict(p); p['ref']=RENAME.get(p['ref'],p['ref'])
    if p['ref'] in CHANGE:
        for k,v in zip(('value','mpn','lcsc','footprint','class','notes'),CHANGE[p['ref']]):
            if v is not None: p[k]=v
    out.append(p)
for ref,value,mpn,lcsc,fp,sub,cls,note,_ in ADD:
    out.append(dict(ref=ref,value=value,mpn=mpn,lcsc=lcsc,footprint=fp,subsystem=sub,populate='1',class_=cls,notes=note))
    out[-1]['class']=out[-1].pop('class_')
nout=[]
for n in nets:
    if n['ref'] in REMOVE: continue
    n=dict(n); n['ref']=RENAME.get(n['ref'],n['ref'])
    if n['ref'] in PINS and PINS[n['ref']] is not None: continue
    if n['ref']=='U_BUCK_TEMP' and n['pad']=='3': n['net']='USBC_EN'      # ALERT (open drain) turns 12V EXT off
    if n['ref']=='U_USB_IOX' and n['pad']=='7': n['net']=''               # P3 read the LTC4368 fault; unused now
    nout.append(n)
for ref,m in PINS.items():
    if m: nout += [dict(ref=ref,pad=pad,pin_name=name,net=net) for pad,(name,net) in m.items()]
for ref,*_,m in ADD:
    nout += [dict(ref=ref,pad=pad,pin_name=name,net=net) for pad,(name,net) in m.items()]
# footprint pad changes: the TPS2597 (10 pads) became the TPS25982 (handled by PINS); the MTP keeps pads 1-3.
removed_p=[p for p in parts if p['ref'] in REMOVE]; removed_n=[n for n in nets if n['ref'] in REMOVE]
for f,rows,fields in ((P2/'parts.csv',out,PF),(P2/'netlist.csv',nout,NF),(OLD/'removed-parts.csv',removed_p,PF),(OLD/'removed-netlist.csv',removed_n,NF)):
    with open(f,'w',newline='') as h:
        w=csv.DictWriter(h,fieldnames=fields,lineterminator='\n'); w.writeheader(); w.writerows(rows)
print(len(parts),'->',len(out),'parts;',len(nets),'->',len(nout),'pads')
