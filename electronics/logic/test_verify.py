#!/usr/bin/env python3
"""Breaks the board on purpose and checks that verify.py catches each break. Run: python3 test_verify.py

Part 1: named breaks that matter; each must be caught by a check that names the fault.
Part 2: every pin is moved to another net, every value and part number is changed, one at a time. All must be caught."""
import contextlib, csv, io, multiprocessing as mp, os, re, shutil, sys, tempfile
from pathlib import Path
import verify as V
LOGIC, PDN = V.HERE, V.HERE.parent/'pdn'
FILES = ['parts.csv','netlist.csv','subsystems.csv','netclasses.csv','switch_ratings.csv','placement_notes.md','positions.csv','CHANGES.md','power_check.py','sim_short.py','lib.pretty/XT60PW-M.kicad_mod','lib.pretty/XT60PW-F.kicad_mod']
def rd(d, f): return list(csv.DictReader(open(d/f, newline='')))
def edit(d, f, fn):
    r = rd(d, f); n = fn(r); assert n, 'the break changed nothing'
    with open(d/f, 'w', newline='') as h: w = csv.DictWriter(h, r[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(r)
def setp(ref, **kw):
    def fn(r): return sum(1 for x in r if x['ref'] == ref and not x.update(kw))
    return ('parts.csv', fn)
def setn(ref, pad, net): return ('netlist.csv', lambda r: sum(1 for x in r if x['ref'] == ref and x['pad'] == pad and not x.update(net=net)))
def swap(ref, a, b):
    def fn(r):
        q = {x['pad']: x for x in r if x['ref'] == ref}; q[a]['net'], q[b]['net'] = q[b]['net'], q[a]['net']; return 2
    return ('netlist.csv', fn)
def setr(ref, **kw): return ('switch_ratings.csv', lambda r: sum(1 for x in r if x['ref'] == ref and not x.update(kw)))
def both(*e): return list(e)
def pset(f, ref, pad, net): return ('pdn/'+f, lambda r: sum(1 for x in r if x['ref'] == ref and x.get('pad') == pad and not x.update(net=net)))
NAMED = [
 ('A1: recovery at occupied address', [setn('U_RECOVERY','2','LOGIC_GND')], 'H8: no two chips share'),
 ('A2: expansion UART crossed', [swap('J_EXP_A_1','5','6')], 'A2: expansion pin access'),
 ('L48: pin 7 joined to 5 V', [setn('J_EXP_A_1','7','+5V_SYS')], 'L48/L57: four limb A pin-7'),
 ('L57: supervisor expansion pins 6 and 7 crossed', [swap('J_EXP_SUP','6','7')], 'L57: supervisor GH8 pin map'),
 ('L57: D7 tap left open', [setn('TP_SUP_D7','1','')], 'L57: D7 and expander P5 are tap-only'),
 ('L58: Orin blade changed', [setp('F_ORIN', value='ATO 58V 15 A', mpn='ATO-58V-15A')], 'L58: 10 A Orin blade'),
 ('L59: CAN1 PHY disconnected from its direct bus', [setn('U_CAN_PHY_1','7','CAN1_H_RAW')], 'L59: motor CAN1 transceiver directly'),
 ('L60: upstream eFuse leaves the Rd detector', [setn('Q_SBCUSB_EN','1','LOGIC_GND')], 'L60: Rp source enables the eFuse only on Rd'),
 ('A4: external RGB disconnected', [setn('J_SUP_RGB_GPIO','3','')], 'light data: one 3.3 V to 5 V buffer'),
 ('A5: missing second positive contact', [setn('J_CAN5V_IN','3','')], 'CAN 5 V plug: pin 1'),
 ('H8: expander back at the fan board expander address', [pset('netlist.csv','U_PDN_IO_EXP','1','PWR_GND')], 'H8: no two chips share'),
 ('H8: battery monitor at 0x40', [pset('netlist.csv','U_BAT_MON','2','PWR_GND')], 'H8: no two chips share'),
 ('H8: temperature chip moved', [pset('netlist.csv','U_PDN_TEMP','5','+5V_PRI')], 'H8: addresses on both'),
 ('H8: first USB-C chip keeps its address', [('pdn/usb_settings.csv', lambda r: sum(1 for x in r if x['register'] == '0x1E' and not x.update(value='0x00')))], 'H8: first USB-C chip'),
 ('H8: link pin 14 moved', [pset('netlist.csv','J_LINK','14','PC_OFF')], 'H8: link pin 14'),
 ('H8: expander pins swapped', [pset('netlist.csv','U_PDN_IO_EXP','9','MODE14')], 'H8: 0x21 expander pins'),
 ('H8: second USB-C chip always on', [pset('netlist.csv','R_PD2_EN','2','PDN_ISO_3V3_IN')], 'H8: second USB-C chip'),
 ('buck coil 4.7 to 0.47 uH', [setp('L_BUCK5_B1', value='0.47uH 13.5A/28A', mpn='SRP1265A-0R47M')], 'bank 1 inductor'),
 ('SPI data pins 11 and 12 swapped', [swap('U_SUP_CANFD_CTRL','11','12')], 'net SUP_D10_SPI_MOSI'),
 ('data port 1 switched off at EN', [setn('U_USBC_PORT_1','6','LOGIC_GND')], 'F3: both data ports'),
 ('backup fuse 0.05 A', [setp('F_LIPO', value='PTC 0.05 A hold 24 V', mpn='BSMD1812-005-24V')], 'rating F_LIPO'),
 ('F1: a second 12 V input comes back', [('parts.csv', lambda r: r.append(dict(next(x for x in r if x['ref'] == 'J_UMBILICAL_LOGIC_XT60'), ref='J_UMBILICAL_ORIN_XT60')) or 1)], 'F1: one 12 V input'),
 ('F1: Jetson branch fed past the limiter', [setn('U_EFUSE_ORIN','5','+5V_SYS')], 'F1: the Jetson branch'),
 ('F2: limiter set too low for 65 W', [setp('R_ORIN_ILM_B', value='470R 1%', mpn='0603WAF4700T5E', lcsc='C23179')], 'F2: the Jetson port delivers 65 W'),
 ('F2: limiter set too high', [setp('R_ORIN_ILM', value='820R 1%', mpn='0603WAF8200T5E', lcsc='C23253')], 'F2: the limiter stays inside'),
 ('F2: trip delay added on ITIMER', [setn('U_EFUSE_ORIN','10','ORIN_DVDT')], 'F2: no trip delay'),
 ('F2: limiter enable divider too high', [setp('R_ORIN_EN_B', value='470k 1%', mpn='0603WAF4703T5E', lcsc='C23178')], 'F2: enable divider'),
 ('F3: port 2 offers 1.5 A', [setn('U_USBC_PORT_2','8','LOGIC_GND')], 'F3: both data ports'),
 ('F3: port 1 power moved to bank 1', [setn('U_EFUSE_PORT_1','5','+5V_SYS')], 'F3: both data ports'),
 ('F3: port VBUS no longer waits for a device', [setn('Q_PORT2_EN','1','LOGIC_GND')], 'F3: data port VBUS waits'),
 ('F3: port limit too low', [setp('R_PORT1_ILM', value='1k 1%', mpn='0603WAF1001T5E', lcsc='C21190')], 'PORT1 current limit'),
 ('F3: regulator set to a lower current limit', [setp('R_BUCK5_B2_MODE_H', value='470k 1%', mpn='0603WAF4703T5E', lcsc='C23178')], 'bank 2 MODE'),
 ('F3: bank 2 voltage lowered below USB limits', [setp('R_BUCK5_B2_FB_TOP', value='20k 1%', mpn='0603WAF2002T5E', lcsc='C4184')], 'F3: voltage at USB-C data port 2'),
 ('G8: pair end resistor changed', [setp('R_CAN_JOINTERM_12', value='330R 1%', mpn='0603WAF3300T5E', lcsc='C23138')], 'bus ends, one pair joined'),
 ('spare end too weak', [setp('R_CAN_SPARE_12', value='1k 1%', mpn='0603WAF1001T5E', lcsc='C21190')], 'bus ends, supervisor on one bus'),
 ('spare end wired to pair 3-4', [setn('R_CAN_SPARE_12', '1', 'CAN_STAR_34_H')], 'pair header'),
 ('G8 (D74): bus 2 header wired to bus 1', [setn('J_CAN_BUS_2', '1', 'CAN1_H_OUT')], 'G8 (D74): each of the four'),
 ('D74: CAN back on a breakout outlet', [('pdn/netlist.csv', lambda r: sum(1 for x in r if x['ref'] == 'J_LIMB_XT30_2P2_5' and x['pad'] == '4' and not x.update(net='CAN1_H_PDN')))], 'D74: no CAN net'),
 ('J5: sensor limit too high for the table', [setp('R_ORIN_LIM_A', value='16k 1%', mpn='0603WAF1602T5E', lcsc='C25765')], 'J5: Jetson row fits'),
 ('J5: sensor limit too low for 65 W', [setp('R_ORIN_LIM_A', value='14.7k 1%', mpn='0603WAF1472T5E', lcsc='C22955')], 'F2: the Jetson port delivers 65 W'),
 ('L-1: shunt back on two ordinary pads', [setp('R_ORIN_SNS', footprint='Resistor_SMD:R_2512_6332Metric')], 'L-1: the shunt uses'),
 ('L-1: sense wire taken from the current pad', [setn('U_ORIN_MON','8','+12V_ORIN_IN')], 'L-1: the shunt uses'),
 ('L-1: a second part on a sense wire', [setn('C_ORIN_IN','1','ORIN_SNS_N')], 'L-1: the shunt uses'),
 ('B2-1: logic board draws more', [setp('R_SCREW_ILM', value='3.3k 1%', mpn='0603WAF3301T5E', lcsc='C22978')], 'B2-1'),
 ('J5: shunt left out of the branch', [setn('U_EFUSE_ORIN','5','+12V_ORIN_IN')], 'F1: the Jetson branch'),
 ('J5: sensor inputs swapped', [swap('U_ORIN_MON','7','8')], 'net ORIN_SNS'),
 ('J5: sensor latches', [setn('U_ORIN_MON','5','+3V3_CLEAN')], 'J5: sensor clears itself'),
 ('J5: trip delay too short', [setp('C_ORIN_EN', value='220pF 50V X7R', mpn='CL10B221KB8NNNC', lcsc='C1603')], 'J5: sensor delay'),
 ('J5: trip delay too long', [setp('R_ORIN_ALERT', value='100k 1%', mpn='0603WAF1003T5E', lcsc='C25803')], 'J5: sensor delay'),
 ('J5: sensor cannot turn the switch off', [setn('R_ORIN_ALERT','2','LOGIC_GND')], 'net ORIN_ALERT_N'),
 ('G15: fuse bypassed', [setn('U_EFUSE_ORIN','5','+12V_LOGIC')], 'G15: backup fuse'),
 ('G15: fuse too small for the limiter', [setp('F_ORIN', value='7A 58V ATO blade fuse, user fitted', mpn='ATO-58V-7A')], 'G15: backup fuse'),
 ('G20: fuse soldered for good', [setp('F_ORIN', populate='1')], 'G20: no fuse'),
 ('G16: terminal limiter bypassed by a resistor', [setn('R_SCREW_EN_T','2','+12V_SCREW')], 'G16: 12 V terminal only'),
 ('G16: terminal trip delay added', [setn('U_EFUSE_SCREW','10','SCREW_DVDT')], 'G16: 12 V terminal only'),
 ('G16: terminal limit too low', [setp('R_SCREW_ILM', value='10k 1%', mpn='0603WAF1002T5E', lcsc='C25804')], 'G16: 12 V terminal limit'),
 ('G17: OVLO used as an enable again', [setn('U_EFUSE_PORT_2','2','USBC_PORT2_ATTACH_N')], 'G17: every TPS259470A'),
 ('G17: data port enable divider too stiff', [setp('R_PORT1_EN_T', value='100k 1%', mpn='0603WAF1003T5E', lcsc='C25803')], 'G17: data port 1 enable'),
 ('G17: header pull-up back to 100k', [setp('R_LAPTOP_MODE_PU', value='100k 1%', mpn='0603WAF1003T5E', lcsc='C25803')], 'G17: header enable'),
 ('G17: attach transistor gate moved', [setn('Q_PORT2_EN','1','USBC_PORT1_ATTACH_N')], 'G17: no device attached'),
 ('G17: Orange Pi enable divider too low', [setp('R_SBCUSB_EN_B', value='100k 1%', mpn='0603WAF1003T5E', lcsc='C25803')], 'G17: Orange Pi USB-C enable'),
 ('G19: soft start back to 10 nF', [setp('C_ORIN_DVDT', value='10nF 50V X7R', mpn='0603B103K500NT', lcsc='C57112')], 'G19: soft start'),
 ('L65: Orin limiter retries on its own', [setp('U_EFUSE_ORIN', mpn='TPS259814ARPWR', lcsc='C5219029')], 'G22/L65: Orin latches'),
 ('L65: Orin fault pull-up is grounded', [setn('R_ORIN_FLT_PU','2','LOGIC_GND')], 'supply XIAO_SUP_3V3_LOCAL feeds exactly'),
 ('L65: Orin gate held high at boot', [setn('R_ORIN_REARM_PD','2','XIAO_SUP_3V3_LOCAL')], 'supply XIAO_SUP_3V3_LOCAL feeds exactly'),
 ('F5: our table edited', [('CHANGES.md', 'TABLE')], 'F5: shared 12 V table'),
 ('bank 2 feedback back to bank 1 values', [setp('R_BUCK5_B2_FB_TOP', value='75k 1%', mpn='0603WAF7502T5E', lcsc='C23242'), setp('R_BUCK5_B2_FB_BOT', value='10k 1%', mpn='0603WAF1002T5E', lcsc='C25804')], 'bank 2 voltage'),
 ('bank 2 far too high', [setp('R_BUCK5_B2_FB_TOP', value='56k 1%', mpn='0603WAF5602T5E', lcsc='C23206')], 'SBC supply with no load'),
 ('eFuse limit too low', [setp('R_SBCUSB_ILM', value='1k 1%', mpn='0603WAF1001T5E')], 'SBCUSB current limit'),
 ('supervisor USB wired straight to the hub', [('netlist.csv', lambda r: sum(1 for x in r if x['net'] == 'XIAO_SUP_USB_DM' and not x.update(net='HUB2_SUP_DM')))], 'Q_SUP_USB_DM'),
 ('supervisor USB switch fitted backwards', [swap('Q_SUP_USB_DP','2','3')], 'Q_SUP_USB_DP'),
 ('USB switch gate on the backup supply', [setn('Q_SUP_USB_DM','1','XIAO_SUP_3V3_LOCAL')], 'Q_SUP_USB_DM'),
 ('CAN board end removed', [setp('R_CAN_TERM_2', value='1k 1%', mpn='0603WAF1001T5E')], 'CAN2 board end'),
 ('pair end wrong value', [setp('R_CAN_JOINTERM_12', value='220R 1%', mpn='0603WAF2200T5E')], 'bus ends, one pair joined'),
 ('CAN choke windings crossed', [swap('L_CAN_CMC_1','3','4')], 'CAN1 choke'),
 ('CAN H and L crossed at a chip', [swap('U_CAN_PHY_3','6','7')], 'U_CAN_PHY_3 pins'),
 ('D47: isolator data pins crossed', [swap('U_CAN_ISO_3','12','13')], 'U_CAN_ISO_3 pins'),
 ('D47: CAN transceiver left in standby', [setn('U_CAN_PHY_2','8','+5V_CAN_ISO_BUS')], 'U_CAN_PHY_2 pins'),
 ('D47: CAN transceiver logic supply missing', [setn('U_CAN_PHY_SUP_5','5','CAN_ISO_GND')], 'U_CAN_PHY_SUP_5 pins'),
 ('CAN side fed from logic 5 V', [setn('U_CAN_ISO_1','14','+5V_SYS')], 'CAN isolator pins 1-8'),
 ('an extra part across the isolation gap', [setn('R_SUP_BACK_PU','2','CAN_ISO_GND')], 'isolation gap'),
 ('laptop/SBC switch shorts the 5 V', [setn('SW_UP_SBC_MODE','2','+5V_SYS')], 'mode switch carries control'),
 ('both SBC outputs on at once', [setn('U_EFUSE_SBC_HDR','1','SBC_USB_MODE')], 'mode laptop'),
 ('upstream VBUS always on', [setn('Q_SBCUSB_EN','1','LOGIC_GND')], 'upstream VBUS waits'),
 ('bank 2 loses its second input capacitor', [('netlist.csv', lambda r: sum(1 for x in r if x['ref'] == 'C_BUCK5_B2_IN4' and x['pad'] == '1' and not x.update(net='+5V_SYS')))], 'bank 2 input capacitors'),
 ('data port 2 controller moved to bank 1', [('netlist.csv', lambda r: sum(1 for x in r if x['ref'] == 'U_USBC_PORT_2' and x['net'] == '+5V_USBC_BANK2' and not x.update(net='+5V_SYS')))], 'F3: both data ports'),
 ('display on main 3.3 V (dead on backup)', [setn('J_LOGIC_OLED_I2C','2','+3V3_CLEAN')], 'J_LOGIC_OLED_I2C runs'),
 ('SBC cable contact overloaded', [setr('J_USBC_UPSTREAM_DATA', continuous_a='3.0', rating_a='9')], 'rating J_USBC_UPSTREAM_DATA'),
 ('SBC connector row written for 1 A', [setr('J_USBC_UPSTREAM_DATA', continuous_a='1.0', min_margin='1.5')], 'rating J_USBC_UPSTREAM_DATA'),
 ('bank 2 feed-forward capacitor too large', [setp('C_BUCK5_B2_FF', value='470pF 50V X7R', mpn='0603B471K500NT', lcsc='C1620')], 'bank 2 feed-forward'),
 ('rating row for a weaker load than the real one', [setr('J_ORIN_12V_XT60', continuous_a='4')], 'rating J_ORIN_12V_XT60'),
 ('light buffer powered from 3.3 V', [setn('U_RGB_BUF', '5', '+3V3_CLEAN'), setn('C_RGB_BUF', '1', '+3V3_CLEAN')], 'light data: one 3.3 V to 5 V buffer'),
 ('light buffer input left floating', [setp('R_RGB_PD', value='1M 1%', mpn='0603WAF1004T5E')], 'buffer reads the supervisor data'),
 ('crystal load pins crossed to ground', [swap('Y_USB_HUB1','1','2')], 'hub crystals'),
 ('two parts placed on top of each other', [('positions.csv', lambda r: sum(1 for x in r if x['ref'] == 'R_CAN_TERM_1' and not x.update(x='127', y='42.8')))], 'every part fits'),
 ('spring contact moved 1 mm', [('placement_notes.md', 'CONTACT')], 'contacts land on'),
 ('power board CAN 5 V limit too low', [('pdn/parts.csv', lambda r: sum(1 for x in r if x['ref'] == 'R_CAN5_SET' and not x.update(value='75kohm 1%')))], 'CAN 5 V limit carries'),
 ('power board CAN 5 V too low', [('pdn/parts.csv', lambda r: sum(1 for x in r if x['ref'] == 'R_B5_T' and not x.update(value='43kohm 1%')))], 'motor CAN chips stay'),
 ('D74: a far-end resistor back on the breakout', [('pdn/breakout/parts.csv', lambda r: r.append(dict(r[-1], ref='R_CAN_FAR_1')) or 1)], 'D74: no CAN net'),
 ('power board CAN 5 V plug pins swapped', [('pdn/netlist.csv', lambda r: [x.update(net='PWR_GND' if x['pad'] == '1' else 'CAN_5V') for x in r if x['ref'] == 'J_CAN5V_OUT' and x['pad'] in ('1','2')])], 'CAN 5 V cable'),
 ('our CAN 5 V plug pins swapped', [swap('J_CAN5V_IN','1','2')], 'CAN 5 V plug: pin 1'),
 ('+ mark beside the wrong pin of the CAN 5 V plug', [('placement_notes.md', ('"text": "+",\n    "pad": "1"', '"text": "+",\n    "pad": "2"'))], 'a + mark beside pin 1'),
 ('CAN H and L swapped on our data plug', [swap('J_CAN_BUS_1','1','3')], 'bus k is CANH on pin 1'),
 ('5 V on a CAN header', [setn('J_CAN_BUS_4','2','+5V_CAN_ISO_BUS')], 'D74, Round 14: each CAN header is GH3'),
 ('D64: a screw terminal left for hand soldering', [setp('J_SCREW_LOGIC_5V', populate='0')], 'D64: no hand soldering'),
 ('D64: an unlisted through-hole part sent to the machine', [setp('J_SCREW_LOGIC_5V', mpn='DG128-2.54-2P')], 'except the D64 through-hole plugs'),
 ('D74: a CAN header of another family', [setp('J_CAN_BUS_3', mpn='B3B-PH-K-S(LF)(SN)')], 'D74, Round 14: each CAN header is GH3'),
 ('Round 14: a 2-pin CAN header the 5 V plug fits', [setp('J_CAN_BUS_2', mpn='B2B-XH-A(LF)(SN)')], 'D74, Round 14: each CAN header is GH3'),
 ('Round 14: shunt label names the wrong pins', [('placement_notes.md', ('"text": "6-8 SPARE"', '"text": "4-6 SPARE"'))], 'Round 14: JP_CAN_JOIN_ALL silk'),
 ('Round 14: shunt label moved under the join header', [('placement_notes.md', ('"text": "2-4 JOIN",\n     "x": 94.4,', '"text": "2-4 JOIN",\n     "x": 100.9,'))], 'Round 14: JP_CAN_JOIN_ALL silk'),
 ('Round 14: shunt label too small to read', [('placement_notes.md', ('"shunt_label_mm": 1.0', '"shunt_label_mm": 0.6'))], 'D40: the shared numbers'),
 ('Round 14: CAN L beside H on pin 2', [setn('J_CAN_BUS_1','2','CAN1_L_OUT'), setn('J_CAN_BUS_1','3','')], 'J_CAN_BUS_k order'),
 ('power board data link swapped', [('pdn/netlist.csv', lambda r: [x.update(net='PDN_ISO_I2C_SCL') for x in r if x['ref'] == 'J_PDN_TELEM_QWIIC' and x['pad'] == '3'])], 'data link'),
 ('power board 12 V cable reversed', [('pdn/netlist.csv', lambda r: [x.update(net='LOGIC_GND') for x in r if x['ref'] == 'J_UMBILICAL_PDN_XT60' and x['pad'] == '1'])], '12 V cable'),
 ('12 V plugs swapped: live side male', [('pdn/parts.csv', lambda r: sum(1 for x in r if x['ref'] == 'J_UMBILICAL_PDN_XT60' and not x.update(mpn='XT60PW-M')))], '12 V plugs'),
 ('12 V supply too small', [('pdn/parts.csv', lambda r: sum(1 for x in r if x['ref'] == 'U_ISO_12V' and not x.update(value='isolated 12 V 16.7 A')))], 'F5: shared 12 V table'),
 ('12 V screw terminal grows', [setp('R_SCREW_ILM', value='3.9k 1%', mpn='0603WAF3901T5E', lcsc='C23018')], 'F5: shared 12 V table'),
 ('a supply net with no copper area', [('placement_notes.md', 'NOZONE')], 'every pour or plane'),
 ('pair rule on a net with three pads', [('netclasses.csv', lambda r: sum(1 for x in r if 'USB_UP_DP_CONN' in x['nets'] and not x.update(pair='X')))], 'a coupled pair'),
 ('regulator coil moved 12 mm from its chip', [('positions.csv', lambda r: sum(1 for x in r if x['ref'] == 'L_BUCK5_B1' and not x.update(x=str(float(x['x'])+12))))], 'regulators: coil within'),
 ('a footprint with 0.2 mm holes', [setp('U_USBC_PORT_1', footprint='Package_DFN_QFN:Texas_RNP0030B_WQFN-30-1EP_4x6mm_P0.5mm_EP1.8x4.5mm_ThermalVias')], 'holes are'),
 ('breakout socket far from its module', [('positions.csv', lambda r: sum(1 for x in r if x['ref'] == 'J_EXP_A_2' and not x.update(x='5', y='5')))], 'each expansion port is within 40 mm'),
]
def mvp(ref, **kw): return ('positions.csv', lambda r: sum(1 for x in r if x['ref'] == ref and not x.update({k: str(v) for k, v in kw.items()})))
NAMED += [
 ('D40: plug moved in front of another', [mvp('J_EXP_A_1', x=66.0, y=100.0, rotation=0)], 'D40/L47: upright hand space'),
 ('D40: two plugs 2 mm apart in a row', [mvp('J_EXP_A_1', x=44.4, y=108.0)], 'D40: upright plugs are at least'),
 ('D40: XT60 plugs too close', [mvp('J_ORIN_12V_XT60', x=32)], 'D40: XT60 plugs'),
 ('D40: USB-C ports too close', [mvp('J_USBC_DATA_15W_2', y=53.0)], 'D40: USB-C plugs are at least'),
 ('D40: module moved next to another', [mvp('U_XIAO_4', x=53, y=36)], 'D40: 10 mm past both ends'),
 ('D40: two screws moved away', [('positions.csv', lambda r: sum(1 for x in r if x['ref'] in ('H_LOGIC_HS_M3_6','H_LOGIC_HS_M3_5') and not x.update(x='84', y='100')))], 'D40: a screw is near'),
 ('D40: debug header beside the fuse', [mvp('J_EXP_B_4', x=24.7, y=33, rotation=90)], 'D40: Jetson fuse'),
 ('D40: label moved under a part', [('placement_notes.md', 'LABEL')], 'D40: every plug has a readable label'),
 ('D40: label too small', [('placement_notes.md', 'SMALL')], 'D40: every plug has a readable label'),
 ('D40: free side distance weakened', [('placement_notes.md', 'CLEAR')], 'D40: the shared numbers'),
 ('D40: a hand plug declared exempt', [('placement_notes.md', 'BENCH')], 'D40: only jumpers'),
 ('D40: Orange Pi power header back on the exempt list', [('placement_notes.md', 'EXEMPT2')], 'D40: only jumpers'),
 ('D40: RGB/GPIO header back beside the module', [mvp('J_SUP_RGB_GPIO', x=66.8, y=11.2), mvp('J_EXP_B_2', x=79.5, y=74)], 'D40/L47: upright hand space'),
 ('D69: blade clips 13 mm apart', [mvp('XF_ORIN_2', x=32.25)], 'D69: the Jetson blade sits centred'),
 ('D40: fuse holder in a plug lane (height decides, not the name)', [mvp('F_ORIN', x=69.5, y=90.8)], 'D40/L47: upright hand space'),
 ('D40: part shape without a height', [setp('R_SYNC_1', footprint='Resistor_SMD:R_0402_1005Metric')], 'D40: every part shape has a height'),
 ('F07: case names a pin on another net', [('power_check.py', ("'U_EFUSE_ORIN:6', {'J_ORIN_12V_XT60:1': JET}", "'U_EFUSE_ORIN:5', {'J_ORIN_12V_XT60:1': JET}"))], 'F07: every terminal'),
 ('F07: case names a part that is gone', [('power_check.py', ("{'R_ORIN_SNS:1': JET}", "{'R_ORIN_SNS_OLD:1': JET}"))], 'F07: every terminal'),
 ('F07: bank 2 tested at 5 A', [('power_check.py', ("PORTS = {'U_EFUSE_PORT_1:5': 3.0, 'U_EFUSE_PORT_2:5': 3.0}", "PORTS = {'U_EFUSE_PORT_1:5': 1.0, 'U_EFUSE_PORT_2:5': 1.0}"))], 'F07: steady copper cases'),
 ('F07: isolator left out of the CAN copper case', [('power_check.py', ("(f'U_CAN_ISO_{i}:14', CANI)", "(f'U_CAN_PHY_{i}:3', CANI)"))], 'F07: every CAN supply pin'),
 ('F07: isolator return left out of the CAN copper case', [('power_check.py', ("(f'U_CAN_ISO_{i}:9,16', CANI)", "(f'U_CAN_PHY_{i}:2', CANI)"))], 'F07: every CAN supply pin'),
 ('F07: limiter current left out', [('power_check.py', ('LIM5 = 4.56', 'LIM5 = 3.0'))], 'F07: fault copper cases'),
 ('F07: a power net without a case', [('power_check.py', (" ('12 V terminal', '+12V_SCREW'", " ('12 V terminal', '+12V_ORIN_OUT'"))], 'F07: every pour'),
 ('F05: laptop current taken off the case list', [('power_check.py', ('UPG: STRAY2}', 'UPG: 3.0}'))], 'F05: laptop ground'),
 ('F05: one-fault laptop current lowered', [('power_check.py', ('STRAY = 3.30', 'STRAY = 1.0'))], 'F05: laptop ground'),
 ('XT60 tabs back to round holes', [('lib.pretty/XT60PW-M.kicad_mod', ('(drill oval 0.8 1.9)', '(drill 0.8)'))], 'XT60 holes'),
 ('XT60 slot turned sideways', [('lib.pretty/XT60PW-M.kicad_mod', ('(drill oval 0.8 1.9)', '(drill oval 1.9 0.8)'))], 'XT60 holes'),
 ('XT60 outlet tabs back to round holes', [('lib.pretty/XT60PW-F.kicad_mod', ('(drill oval 0.8 1.9)', '(drill 0.8)'))], 'XT60 holes'),
 ('XT60 tab moved 1 mm', [('lib.pretty/XT60PW-M.kicad_mod', ('(at 6.75 -6)', '(at 6.75 -5)'))], 'XT60 holes'),
 ('bank 1 back to 75k and 10k, 1 %', both(setp('R_BUCK5_B1_FB_TOP', value='75k 1%', mpn='0603WAF7502T5E', lcsc='C23242'), setp('R_BUCK5_B1_FB_BOT', value='10k 1%', mpn='0603WAF1002T5E', lcsc='C25804')), 'bank 1 voltage'),
 ('bank 2 back to 30k and 3.9k, 1 %', both(setp('R_BUCK5_B2_FB_TOP', value='30k 1%', mpn='0603WAF3002T5E', lcsc='C22984'), setp('R_BUCK5_B2_FB_BOT', value='3.9k 1%', mpn='0603WAF3901T5E', lcsc='C23018')), 'bank 2 voltage'),
 ('divider resistor of unknown drift', [setp('R_BUCK5_B1_FB_TOP', mpn='ARG03BTC4702')], 'divider: tolerance and drift'),
 ('3.3 V: an unknown board 2 part on our supply', [pset('netlist.csv','U_PDN_IO_EXP','16','PDN_ISO_3V3_IN')], 'every power board part on our 3.3 V'),
 ('3.3 V: a heavy pull-up on the telemetry supply', [('pdn2heavy', 'HEAVY')], 'telemetry plug'),
 ('F9: old 4.7k SDA pull-up', [setp('R_SUP_I2C_SDA_PU', value='4.7k 1%', mpn='0603WAF4701T5E', lcsc='C23162')], 'F9: weak-side low current'),
 ('F9: old 4.7k SCL pull-up', [setp('R_SUP_I2C_SCL_PU', value='4.7k 1%', mpn='0603WAF4701T5E', lcsc='C23162')], 'F9: weak-side low current'),
 ('F9: 1k bus pull-up', [setp('R_SUP_I2C_SDA_PU', value='1k 1%', mpn='0603WAF1001T5E', lcsc='C21190')], 'F9: display pull-ups'),
 ('via rule raised to 1 A', [('power_check.py', ('VIA_J = .5/', 'VIA_J = 1.0/'))], 'via rule'),
 ('F08: simulation ignores its result', [('sim_short.py', ('sys.exit(main())', 'main()'))], 'F08'),
 ('F08: required case called exploratory', [('sim_short.py', ("k == 'required' and pk", "k == 'never' and pk"))], 'F08'),
 ('D40: a mounting hole wired to ground', [('netlist.csv', lambda r: sum(1 for x in r if x['ref'] == 'H_LOGIC_HS_M3_5' and not x.update(pad='1', net='LOGIC_GND')))], 'every mounting hole is bare'),
]
def run(job):
    name, edits, expect = job
    with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as t:
        d = Path(t)/'logic'; p = Path(t)/'pdn'; d.mkdir(); p.mkdir(); (d/'lib.pretty').mkdir()
        for f in FILES: shutil.copy(LOGIC/f, d/f)
        for b in ('pdn','pdn2','pdn/breakout'):   # D49: board 1's motor plugs are on its breakout
            (Path(t)/b).mkdir(exist_ok=True)
            for f in ('parts.csv','netlist.csv','CHANGES.md','usb_settings.csv'):
                if (PDN.parent/b/f).exists(): shutil.copy(PDN.parent/b/f, Path(t)/b/f)
        for f, fn in edits:
            if fn == 'CONTACT':
                s = (d/f).read_text(); n = re.sub(r'("POGO_XIAO1_NRST": \[\s*)(-?[\d.]+)', lambda m: m[1]+str(float(m[2])+1), s); assert n != s; (d/f).write_text(n)
            elif fn == 'TABLE':
                s = (d/f).read_text(); n = re.sub(r'(Jetson port[^|]*\| )[\d.]+', r'\g<1>1.00', s); assert n != s; (d/f).write_text(n)
            elif fn == 'HEAVY':
                g = Path(t)/'pdn2'/'parts.csv'; t_ = g.read_text(); n = re.sub(r'(R_ISOB_SDA,)([\d.]+)k', r'\g<1>0.05k', t_); assert n != t_, 'the break changed nothing'; g.write_text(n)
            elif isinstance(fn, tuple):
                t_ = (d/f).read_text(); assert fn[0] in t_, 'the break changed nothing'; (d/f).write_text(t_.replace(fn[0], fn[1], 1))
            elif fn == 'EXEMPT2':
                t_ = (d/f).read_text(); n = t_.replace('"exempt": [', '"exempt": [\n   "J_SBC_GPIO_5V",'); assert n != t_; (d/f).write_text(n)
            elif fn in ('LABEL','SMALL','CLEAR','BENCH'):
                s = (d/f).read_text()
                n = {'LABEL': lambda: re.sub(r'("J_USBC_UPSTREAM_DATA": \{\s*"text": "[^"]*",\s*"x": )[\d.]+(,\s*"y": )[\d.]+', r'\g<1>4.6\g<2>36.0', s), 'SMALL': lambda: s.replace('"h_mm": 1.5', '"h_mm": 1.2', 1), 'CLEAR': lambda: s.replace('"upright_mm": 10', '"upright_mm": 5'), 'BENCH': lambda: s.replace('"exempt": [', '"exempt": [\n   "J_QWIIC_SUP_PDN",')}[fn]()
                assert n != s; (d/f).write_text(n)
            elif fn == 'NOZONE':
                s = (d/f).read_text(); n = s.replace('"net": "+5V_USBC_BANK2"', '"net": "+5V_SYS"'); assert n != s; (d/f).write_text(n)
            elif f.startswith('pdn/'):   # the part may sit on either power board
                for b in ('pdn','pdn2','pdn/breakout'):
                    try: edit(Path(t)/b, f[4:], fn); break
                    except (AssertionError, FileNotFoundError): pass
                else: raise AssertionError('the break changed nothing')
            else: edit(d, f, fn)
        with contextlib.redirect_stdout(io.StringIO()):
            try: fails = V.verify(d, p)
            except Exception as e: fails = [f'stopped: {type(e).__name__}']
    return name, fails, (any(expect in f for f in fails) if expect else bool(fails))
def jobs():
    P = rd(LOGIC, 'parts.csv'); N = rd(LOGIC, 'netlist.csv'); out = []
    for x in N:
        if x['pad']: out.append((f"pin {x['ref']}.{x['pad']} moved", [setn(x['ref'], x['pad'], 'LOGIC_GND' if x['net'] != 'LOGIC_GND' else '+5V_SYS')], None))
    for x in P:
        if x['mpn']:
            out.append((f"{x['ref']} other part number", [setp(x['ref'], mpn=x['mpn']+'X')], None)); out.append((f"{x['ref']} other LCSC code", [setp(x['ref'], lcsc='C1')], None))
            if x['ref'][0] in 'RCLF' and x['ref'][1] == '_' and not x['ref'].startswith('L_CAN'): out.append((f"{x['ref']} other value text", [setp(x['ref'], value='7.7'+''.join(c for c in x['value'].split()[0] if not c.isdigit() and c != '.')+' '+' '.join(x['value'].split()[1:]))], None))
    for x in rd(LOGIC, 'switch_ratings.csv'): out.append((f"{x['ref']} rating doubled", [setr(x['ref'], rating_a=str(float(x['rating_a'])*2))], None)); out.append((f"{x['ref']} row removed", [('switch_ratings.csv', lambda r, q=x['ref']: (r.remove(next(y for y in r if y['ref'] == q)), 1)[1])], None))
    return out
ALL = []
def by_index(i): return run(ALL[i])
if __name__ == '__main__':
    _, base, _ = run(('untouched', [], None)); 
    if base: print('verify.py fails on the untouched board:', base); sys.exit(1)
    J = jobs(); ALL[:] = NAMED+J
    with mp.get_context('fork').Pool() as pool:
        bad = 0
        for n, f, good in pool.imap(by_index, range(len(NAMED))): bad += not good; print(('caught  ' if good else 'MISSED  ')+n+': '+(', '.join(f)[:110] or 'nothing failed'))
        miss = [n for n, f, good in pool.imap_unordered(by_index, range(len(NAMED), len(ALL)), 4) if not good]
    print(f'\nnamed breaks: {len(NAMED)-bad} of {len(NAMED)} caught by the right check\nsingle changes (pins, values, part numbers): {len(J)-len(miss)} of {len(J)} caught')
    for m in miss: print('MISSED  '+m)
    import subprocess
    runs = [(a, subprocess.run([sys.executable, '-B', str(LOGIC/'sim_short.py'), *a], capture_output=True).returncode) for a in ([], ['--slow', '6'])]
    sim = runs[0][1] == 0 and runs[1][1] == 1; print('short simulation exit codes: normal', runs[0][1], '(want 0), limiter six times slower', runs[1][1], '(want 1)')
    sys.exit(1 if bad or miss or not sim else 0)
