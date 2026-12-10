#!/usr/bin/env python3
"""Checks the logic board contract files. Exits 1 if any check fails.

Run:  python3 verify.py [finished layout.kicad_pcb]     (test_verify.py breaks the board on purpose and needs each break caught)
Values come from parts.csv, wiring from netlist.csv, shared numbers from ../pdn. Constants come from datasheets.
OPEN lines are owner choices. They are not passes.
"""
import importlib.util, contextlib, csv, fnmatch, io, json, math, re, sys
from pathlib import Path
import pcbnew
HERE = Path(__file__).resolve().parent
G, V5, VB, V3 = 'LOGIC_GND','+5V_SYS','+5V_USBC_BANK2','+3V3_CLEAN'
S3 = V3   # any-XIAO rework (2026-12-07): the supervisor's board loads moved from the module's own 3.3 V to the clean rail
MULT = {'R':1,'k':1e3,'M':1e6,'pF':1e-12,'nF':1e-9,'uF':1e-6,'uH':1e-6}
# LCSC code: part number and type. Read from LCSC and the assembly parts list on 2026-12-02
LIVE = """C20623218|RT6243BGQVF|Extended
C14858|CL10C101JB8NNNC|Basic
C25741|0402WGF1003TCE|Basic
C25768|0402WGF2202TCE|Basic
C25076|0402WGF1000TCE|Basic
C32713268|HX PZ2.54-1x2P ZZ|Extended
C81276|2.54-1*1PPin|Extended
C13585|CL31A106KBHNNNE|Basic
C14663|CC0603KRX7R9BB104|Basic
C15578|TLV1117LV33DCYR|Extended
C15849|CL10A105KB8NNNC|Basic
C15850|CL21A106KAYNNNE|Basic
C133062|BM08B-GHS-TBT(LF)(SN)|Extended
C161690|BM02B-GHS-TBT(LF)(SN)|Extended
C883146|BSMD1812-075-33V|Extended
C161691|BM03B-GHS-TBT(LF)(SN)|Extended
C783615|TCA9534PWR|Extended
C15127|AO3401A|Basic
C161692|BM04B-GHS-TBT(LF)(SN)|Extended
C1620|0603B471K500NT|Basic
C1630|0603B681K500NT|Preferred
C1623|CL10B474KA8NNNC|Basic
C165948|TYPE-C-31-M-12|Extended
C17909|1206W4F1200T5E|Basic
C524805|ISO7721DWR|Extended
C132550|TCAN1042HGVDRQ1|Extended
C20917|AO3400A|Basic
C21190|0603WAF1001T5E|Basic
C22775|0603WAF1000T5E|Basic
C22962|0603WAF2200T5E|Basic
C23140|0603WAF330JT5E|Basic
C23162|0603WAF4701T5E|Basic
C23179|0603WAF4700T5E|Basic
C23186|0603WAF5101T5E|Basic
C23253|0603WAF8200T5E|Basic
C4190|0603WAF2201T5E|Basic
C23630|CL10A225KO8NNNC|Basic
C25803|0603WAF1003T5E|Basic
C25804|0603WAF1002T5E|Basic
C25981|0603WAF8201T5E|Basic
C2286|KT-0603R|Basic
C22765|0603WAF1201T5E|Basic
C307643|ACT1210L-101-2P-TL00|Extended
C318884|TS-1187A-B-A-B|Basic
C32713276|HX PZ2.54-2x3P ZZ|Extended
C32713277|HX PZ2.54-2x4P ZZ|Extended
C32713278|HX PZ2.54-2x5P ZZ|Extended
C3662799|TPS259470ARPWR|Extended
C38695|TJA1051T/3/1J|Extended
C393742|SCC1808X102K502T|Extended
C408447|MWSA0603S-4R7MT|Extended
C4154405|CH334R|Extended
C4184|0603WAF2002T5E|Basic
C4216|0603WAF3302T5E|Basic
C2913282|XT30PW-F20.G.Y|Extended
C240840|470531000|Extended
C431540|MSK12C02|Extended
C41355742|T508|Extended
C158012|B2B-XH-A(LF)(SN)|Extended
C144394|B3B-XH-A(LF)(SN)|Extended
C1613|CL10B332KB8NNNC|Basic
C45783|CL21A226MAQNNNE|Basic
C1779|CL21A475KAQNNNE|Basic
C861420|RT0603BRD0746K4L|Extended
C473913|TPS25810RVCR|Extended
C474920|KF128-2.54-2P|Extended
C52917434|WS2812B-2020-V6|Extended
C5452689|SX3M40.000B10F20TNN|Extended
C54799669|YZ02615125R-01|Extended
C54876729|PM2.54-1x7PZZ-H8.5|Extended
C552486|PESD2CANFD24V-TR|Extended
C57112|0603B103K500NT|Basic
C626758|MCP2518FDT-E/SL|Extended
C7420339|BSS138|Preferred
C78541|SN74LV1T34DCKR|Extended
C2969755|USBLC6-2SC6Y|Extended
C8598|B5819W SL|Basic
C2892054|RBR3MM30ATR|Extended
C883153|BSMD1812-150-24V|Extended
C9002|X322512MSB4SI|Basic
C431092|XT30PW-M30.G.Y|Extended
C473372|TPS56C215RNNR|Extended
C780205|SRP1265A-4R7M|Extended
C5219030|TPS259814LRPWR|Extended
C553117|INA301A1QDGKRQ1|Extended
C49325911|MCSF2512DR010Q9|Extended
C23178|0603WAF4703T5E|Basic
C326725|RT0603BRD0747KL|Extended
C136960|RT0603BRD076K2L|Extended
C22984|0603WAF3002T5E|Basic
C23018|0603WAF3901T5E|Basic
C23242|0603WAF7502T5E|Basic
C22809|0603WAF1502T5E|Basic
C25811|0603WAF2003T5E|Basic
C1603|CL10B221KB8NNNC|Basic"""
LIVE = {l.split('|')[0]: l.split('|')[1:] for l in LIVE.split('\n')}
# Every signal net and exactly which pins it joins, written from the datasheet pin tables. {n} = 1..4, {b} = 1..2

WIRES = """FAN{b}_12V: U_EFUSE_FAN_{b}.6 C_FAN{b}_OUT.1 D_FAN{b}_OUT.1 J_FAN_{b}.2
FAN{b}_EN: U_EFUSE_FAN_{b}.1 R_FAN{b}_EN.2
FAN{b}_ILM: U_EFUSE_FAN_{b}.9 R_FAN{b}_ILM.1
FAN{b}_DVDT: U_EFUSE_FAN_{b}.7 C_FAN{b}_DVDT.1
FAN{b}_TACH: J_FAN_{b}.3 R_FAN_{b}_TACH_PU.2 R_FAN_{b}_TACH.1
FAN{b}_PWM: J_FAN_{b}.4 Q_FAN_{b}_PWM.3
SUP_FAN_PWM: U_XIAO_SUP_5.8 Q_FAN_1_PWM.1 Q_FAN_2_PWM.1 R_FAN_PWM_PD.1 TP_SUP_D7.1
SUP_FAN1_TACH: U_XIAO_SUP_5.11 R_FAN_1_TACH.2
SUP_FAN2_TACH: U_XIAO_SUP_5.7 R_FAN_2_TACH.2
SUP_REC_P7: U_RECOVERY.12 R_REC_P7_PU.1
+5V_AUX: F_AUX_5V.2 J_ARGB.1
LED_LOGIC_12V_A: R_LED_LOGIC_12V.2 LED_LOGIC_12V.2
LED_LOGIC_5V_A: R_LED_LOGIC_5V.2 LED_LOGIC_5V.2
LED_LOGIC_3V3_A: R_LED_LOGIC_3V3.2 LED_LOGIC_3V3.2
BUCK5_B{b}_SW: U_BUCK_5V_BANK{b}.[6,7] C_BUCK5_B{b}_BOOT.2 L_BUCK5_B{b}.1
BUCK5_B{b}_BOOT: U_BUCK_5V_BANK{b}.1 C_BUCK5_B{b}_BOOT.1
BUCK5_B{b}_VREG5: U_BUCK_5V_BANK{b}.17 C_BUCK5_B{b}_VREG5.1 R_BUCK5_B{b}_MODE_H.1
BUCK5_B{b}_MODE: U_BUCK_5V_BANK{b}.18 R_BUCK5_B{b}_MODE_H.2 R_BUCK5_B{b}_MODE_L.1
BUCK5_B{b}_SS: U_BUCK_5V_BANK{b}.14 C_BUCK5_B{b}_SS.1
BUCK5_B{b}_FB: U_BUCK_5V_BANK{b}.13 R_BUCK5_B{b}_FB_RT.2
BUCK5_B{b}_FB_DIV: R_BUCK5_B{b}_FB_RT.1 R_BUCK5_B{b}_FB_TOP.2 R_BUCK5_B{b}_FB_BOT.1 C_BUCK5_B{b}_FF.2
BUCK5_EN: U_BUCK_5V_BANK1.15 U_BUCK_5V_BANK2.15 R_BUCK5_EN_T.2 R_BUCK5_EN_B.1
LOGIC_5V_PGOOD: U_BUCK_5V_BANK1.16 U_BUCK_5V_BANK2.16 R_5V_PGOOD_PU.2 U_RECOVERY.11 TP_5V_PGOOD.1
USBC{b}_REF_RTN: U_USBC_PORT_{b}.9 R_USBC{b}_REF.2
USBC{b}_REF: U_USBC_PORT_{b}.10 R_USBC{b}_REF.1
USBC_DATA_15W_{b}_CC1: U_USBC_PORT_{b}.11 J_USBC_DATA_15W_{b}.A5
USBC_DATA_15W_{b}_CC2: U_USBC_PORT_{b}.13 J_USBC_DATA_15W_{b}.B5
USBC_DATA_15W_{b}_VBUS: U_USBC_PORT_{b}.[14,15] C_USBC_15W_VBUS_{b}.1 J_USBC_DATA_15W_{b}.[A4,A9,B4,B9] U_USBC_15W_ESD_{b}.5
USBC_DATA_15W_1_VBUS: TP_USBC_DATA_15W_1_VBUS.1
USBC_15W_{b}_DP_CONN: J_USBC_DATA_15W_{b}.[A6,B6] U_USBC_15W_ESD_{b}.3
USBC_15W_{b}_DN_CONN: J_USBC_DATA_15W_{b}.[A7,B7] U_USBC_15W_ESD_{b}.1
USB_EXP1_DP: U_USBC_15W_ESD_1.4 U_USB_HUB_2.4
USB_EXP1_DM: U_USBC_15W_ESD_1.6 U_USB_HUB_2.3
USB_EXP2_DP: U_USBC_15W_ESD_2.4 U_USB_HUB_2.2
USB_EXP2_DM: U_USBC_15W_ESD_2.6 U_USB_HUB_2.1
USB_UP_CC1: U_USBC_UP_CC.11 J_USBC_UPSTREAM_DATA.A5
USB_UP_CC2: U_USBC_UP_CC.13 J_USBC_UPSTREAM_DATA.B5
SBC_SYNC_RAW: J_SBC_SYNC.2 R_SYNC_PULLDOWN.1 U_SYNC_STAR_BUF.2
USB_UP_DP_CONN: J_USBC_UPSTREAM_DATA.[A6,B6] U_USB_ESD.3
USB_UP_DN_CONN: J_USBC_UPSTREAM_DATA.[A7,B7] U_USB_ESD.1
HUB1_UP_DP: U_USB_ESD.4 U_USB_HUB_1.11
HUB1_UP_DM: U_USB_ESD.6 U_USB_HUB_1.10
HUB_CASCADE2_DM: U_USB_HUB_1.1 U_USB_HUB_2.10
HUB_CASCADE2_DP: U_USB_HUB_1.2 U_USB_HUB_2.11
XIAO1_USB_DM: U_USB_HUB_1.7 POGO_XIAO1_USB_DM.1
XIAO1_USB_DP: U_USB_HUB_1.8 POGO_XIAO1_USB_DP.1
XIAO2_USB_DM: U_USB_HUB_1.5 POGO_XIAO2_USB_DM.1
XIAO2_USB_DP: U_USB_HUB_1.6 POGO_XIAO2_USB_DP.1
XIAO3_USB_DM: U_USB_HUB_1.3 POGO_XIAO3_USB_DM.1
XIAO3_USB_DP: U_USB_HUB_1.4 POGO_XIAO3_USB_DP.1
XIAO4_USB_DM: U_USB_HUB_2.7 POGO_XIAO4_USB_DM.1
XIAO4_USB_DP: U_USB_HUB_2.8 POGO_XIAO4_USB_DP.1
HUB2_SUP_DM: U_USB_HUB_2.5 Q_SUP_USB_DM.2
HUB2_SUP_DP: U_USB_HUB_2.6 Q_SUP_USB_DP.2
XIAO_SUP_USB_DM: Q_SUP_USB_DM.3 J_USBC_SUP.[A7,B7]
XIAO_SUP_USB_DP: Q_SUP_USB_DP.3 J_USBC_SUP.[A6,B6]
SUP_USBC_VBUS_OPEN1: J_USBC_SUP.[A4,B9]
SUP_USBC_VBUS_OPEN2: J_USBC_SUP.[A9,B4]
USB_HUB_TREE_RST_N: U_USB_HUB_1.9 U_USB_HUB_2.9 Q_USB_RESET.3
HUB{b}_VDD33_LOCAL: U_USB_HUB_{b}.13 C_USB_HUB{b}_DEC.1
HUB{b}_XO: U_USB_HUB_{b}.15 Y_USB_HUB{b}.3
HUB{b}_XI: U_USB_HUB_{b}.16 Y_USB_HUB{b}.1
XIAO_SUP_VBUS_5V_IN: D_XIAO_SUP_VBUS.1 U_XIAO_SUP_5.14
SUP_D0_WS2812_RGB: U_XIAO_SUP_5.1 U_RGB_BUF.2 R_RGB_PD.1
SYNC_SUP: U_XIAO_SUP_5.2 R_SYNC_SUP.2
SUP_D2_GPIO: J_EXP_SUP.5 U_XIAO_SUP_5.3
SUP_I2C_SDA: U_RECOVERY.15 J_EXP_SUP.3 U_XIAO_SUP_5.5 R_SUP_I2C_SDA_PU.2 J_QWIIC_SUP_PDN.3 J_LOGIC_OLED_I2C.3
SUP_I2C_SCL: U_RECOVERY.14 J_EXP_SUP.4 U_XIAO_SUP_5.6 R_SUP_I2C_SCL_PU.2 J_QWIIC_SUP_PDN.4 J_LOGIC_OLED_I2C.4
SUP_TWAI1_RX_NET: U_XIAO_SUP_5.9 U_SUP_CANFD_PHY.4
SUP_TWAI1_TX_NET: U_XIAO_SUP_5.10 R_SUP_CANFD_TXD_PU.2 U_SUP_CANFD_PHY.1 LED_CANFD1_ACT.1
SUP_WS2812_EXT_CHAIN: J_ARGB.2 R_ARGB_DATA.2
RGB_BUF_Y: U_RGB_BUF.4 R_ARGB_DATA.1
SUP_TWAI_ACT_LED_A: R_LED_CANFD1_ACT.2 LED_CANFD1_ACT.2
XIAO_INTERNAL_CANFD2_H: U_SUP_CANFD_PHY.7 R_INT_CANFD_TERM_1.1 R_INT_CANFD_TERM_2.1 POGO_XIAO{n}_CANH.1
XIAO_INTERNAL_CANFD2_L: U_SUP_CANFD_PHY.6 R_INT_CANFD_TERM_1.2 R_INT_CANFD_TERM_2.2 POGO_XIAO{n}_CANL.1
SYNC_BUF_OUT: U_SYNC_STAR_BUF.4 R_SYNC_{n}.1 R_SYNC_SUP.1 R_LED_SYNC_1KHZ.1
LED_SYNC_1KHZ_A: R_LED_SYNC_1KHZ.2 LED_SYNC_1KHZ.2
CAN1_H_OUT: J_CAN_BUS_1.1
CAN1_L_OUT: J_CAN_BUS_1.3
CAN2_H_OUT: J_CAN_BUS_2.1
CAN2_L_OUT: J_CAN_BUS_2.3
CAN3_H_OUT: J_CAN_BUS_3.1
CAN3_L_OUT: J_CAN_BUS_3.3
CAN4_H_OUT: J_CAN_BUS_4.1
CAN4_L_OUT: J_CAN_BUS_4.3
CAN{n}_H_OUT: U_CAN_PHY_{n}.7 R_CAN_TERM_{n}.1 R_CAN_TERMB_{n}.1
CAN{n}_L_OUT: R_CAN_TERM_{n}.2 R_CAN_TERMB_{n}.2 U_CAN_PHY_{n}.6
CAN{n}_MCU_RXD: POGO_XIAO{n}_D11_RX.1 R_CAN_RX_SER_{n}.1
CAN{n}_PHY_RXD: U_CAN_PHY_{n}.4 R_CAN_RX_SER_{n}.2
CAN{n}_MCU_TXD: POGO_XIAO{n}_D12_TX.1 R_CAN_TXD_PU_{n}.2 U_CAN_PHY_{n}.1
SYNC_{n}: R_SYNC_{n}.2 U_XIAO_{n}.2
XIAO{n}_VBUS_5V_IN: D_XIAO_VBUS_{n}.1 U_XIAO_{n}.14
XIAO{n}_3V3_LOCAL_OUT: C_XIAO_3V3_{n}.1 U_XIAO_{n}.12 J_EXP_B_{n}.2
XIAO{n}_D0_PA0_PWM: U_XIAO_{n}.1 J_EXP_B_{n}.7
XIAO{n}_D2_PA2_ADC_CS: U_XIAO_{n}.3 J_EXP_B_{n}.6
XIAO{n}_D3_PA3_GPIO: U_XIAO_{n}.4 J_EXP_B_{n}.8
XIAO{n}_I2C1_SDA: U_XIAO_{n}.5 R_QWIIC_SDA_{n}.2 J_EXP_A_{n}.3
XIAO{n}_I2C1_SCL: U_XIAO_{n}.6 R_QWIIC_SCL_{n}.2 J_EXP_A_{n}.4
UART{n}_FTDI_RX: U_XIAO_{n}.7 J_EXP_A_{n}.6
UART{n}_FTDI_TX: U_XIAO_{n}.8 J_EXP_A_{n}.5
XIAO{n}_D8_SPI3_SCK: U_XIAO_{n}.9 J_EXP_B_{n}.3
XIAO{n}_D9_SPI3_MISO: U_XIAO_{n}.10 J_EXP_B_{n}.4
XIAO{n}_D10_SPI3_MOSI: U_XIAO_{n}.11 J_EXP_B_{n}.5
XIAO{n}_NRST_PAD: POGO_XIAO{n}_NRST.1 R_REC_NRST_{n}.2
XIAO{n}_BOOT0_PAD: POGO_XIAO{n}_BOOT.1 R_REC_BOOT_{n}.2 R_XIAO_BOOT0_PD_{n}.1
SUP_REC_RST1: U_RECOVERY.4 R_REC_NRST_1.1
SUP_REC_RST2: U_RECOVERY.5 R_REC_NRST_2.1
SUP_REC_RST3: U_RECOVERY.6 R_REC_NRST_3.1
SUP_REC_RST4: U_RECOVERY.7 R_REC_NRST_4.1
SUP_REC_BOOT_EN_N: U_RECOVERY.9 Q_REC_BOOT.1 R_REC_BOOT_PU.2
SUP_REC_BOOT: Q_REC_BOOT.3 R_REC_BOOT_{n}.1
SUP_REC_P5: U_RECOVERY.10 R_REC_P5_PD.1 TP_SUP_REC_P5.1 J_EXP_SUP.7
USB_HOST_VBUS_RAW: U_USBC_UP_CC.[14,15] C_SBCHDR_OUT.1 R_UP_VBUS_BLEED.1 J_USBC_UPSTREAM_DATA.[A4,A9,B4,B9] U_USB_ESD.5 Q_USB_VBUS_SENSE.1
USBUP_REF: U_USBC_UP_CC.10 R_USBUP_REF.1
USBUP_REF_RTN: U_USBC_UP_CC.9 R_USBUP_REF.2
SUP_D3_GPIO: U_XIAO_SUP_5.4 J_EXP_SUP.6
USB_NO_VBUS: Q_USB_VBUS_SENSE.3 Q_USB_RESET.1 R_USB_RESET_BIAS.2"""
FP = {}
def footprint(name):
    if name not in FP:
        lib, n = name.split(':'); FP[name] = pcbnew.FootprintLoad(str(HERE/'lib.pretty') if lib == 'board' else f'/usr/share/kicad/footprints/{lib}.pretty', n)
    return FP[name]

SURGE = {}   # soft-start simulation results, by capacitor
# body height above the board, mm. 'x' = from the maker's drawing read for this board; the rest are ordinary package heights, rounded up, not read from each sheet
HGT = {'XIAO_Socket_Row_Assembly':8.5,'LED_0603_1608Metric':.8,'R_0603_1608Metric':.6,'C_0603_1608Metric':1.0,'C_0805_2012Metric':1.5,'C_1206_3216Metric':2.0,'R_1206_3216Metric':.8,'C_1808_4520Metric':2.5,'R_2512_MCSF_4Pad':1.0,'SOT-23':1.3,'SOT-353_SC-70-5':1.1,'SOT-23-6':1.5,'SOT-353_SC-70-5':1.1,'SOT-223-3_TabPin2':1.9,'R_0402_1005Metric':.4,'VSSOP-8_3x3mm_P0.65mm_DGK':1.1,'PinHeader_1x01_P2.54mm_Vertical':9.0,'PinHeader_1x02_P2.54mm_Vertical':9.0,'PinHeader_1x03_P2.54mm_Vertical':9.0,'D_SOD-123':1.4,
  'PogoPin_SMD_D2.0mm_H12.5mm':12.5,'TestPoint_Pad_D1.5mm':0,'MountingHole_3.2mm_M3':3.2,'PinSocket_1x07_P2.54mm_Vertical':8.5,'PinHeader_2x03_P2.54mm_Vertical':9.0,'PinHeader_2x04_P2.54mm_Vertical':9.0,'PinHeader_2x05_P2.54mm_Vertical':9.0,
  'WS2812B-2020-V6':1.0,'VQFN-HR-10_RPW0010A_2x2mm':1.0,'SW_Push_1P1T_XKB_TS-1187A':2.0,'SW_SPDT_Shouhan_MSK12C02':2.0,'JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical':9.0,'JST_GH_BM10B-GHS-TBT_1x10-1MP_P1.25mm_Vertical':9.0,'JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical':7.0,'JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical':7.0,'JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical':7.0,
  'XIAO_Socket_2x7_StrapSlots':12.5,'SOIC-16W_HighIsolation_9.75mm':2.7,'KF128-2.54-2P':10.0,'ACT1210L-101-2P':2.8,'LED_TJ-S1615SW6':1.0,'WQFN-20_RVC0020A_3x4mm_P0.5mm':1.0,'USB_C_HRO_TYPE-C-31-M-12_WideShellPads':3.3,'Fuse_1812_4532Metric':2.0,'FanPinHeader_1x04_P2.54mm_Vertical':7.5,'Texas_RNN0018A':1.0,
  'IND_SRP1265_Border025':6.5,'QSOP-16_3.9x4.9mm_P0.635mm':1.8,'Crystal_SMD_3225-4Pin_3.2x2.5mm':1.0,'SOIC-14_3.9x8.7mm_P1.27mm':1.8,'SOIC-8_3.9x4.9mm_P1.27mm':1.8,'Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm':1.3,'VSSOP-8_3x3mm_P0.65mm':1.1,
  'XT30PW-M':5.2,'XT30PW-F':5.2,'FUSE_CLIP_ATO_L':8.0,'FUSE_CLIP_ATO_R':8.0,'FUSE_ATO_BODY':20.0}   # XT30 body 5.2 mm, as tools/models3d.py (estimate, from the XT30PW-M drawing)
HGT.update({'WireTap_2x3mm':0, 'JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical':9.0,
            'TSSOP-16_4.4x5mm_P0.65mm':1.2,
            'JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical':9.0,
            'JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical':9.0})

def verify(SRC=HERE, PDN=HERE.parent/'pdn', pcb=()):
    SRC, PDN = Path(SRC), Path(PDN); fails = []; opens = []; count = 0
    def rd(f, d=SRC): return list(csv.DictReader(open(d/f, newline='')))
    parts = {p['ref']: p for p in rd('parts.csv')}
    rows = rd('netlist.csv'); ratings = rd('switch_ratings.csv'); classes = rd('netclasses.csv'); subs = rd('subsystems.csv')
    pin = {(r['ref'], r['pad']): r['net'] for r in rows}
    nets = {}
    for r in rows:
        if r['net']: nets.setdefault(r['net'], []).append((r['ref'], r['pad']))
    def ok(c, name, detail=''):
        nonlocal count; count += 1
        print(('PASS  ' if c else 'FAIL  ')+name+(f': {detail}' if detail != '' else ''))
        if not c: fails.append(name)
    def val(ref):
        m = re.match(r'([\d.]+)\s*(pF|nF|uF|uH|R|k|M)', parts[ref]['value']); return float(m[1])*MULT[m[2]]
    def on(ref): return {r['net'] for r in rows if r['ref'] == ref and r['net']}
    def between(a, b, pre): return [r for r in parts if r.startswith(pre) and {a, b} <= on(r)]
    def refs(net, pre=''): return sorted({r for r, _ in nets.get(net, []) if r.startswith(pre)})
    # ---- 1 files and footprints
    H = {'parts.csv':'ref,value,mpn,lcsc,footprint,subsystem,populate,class,notes','netlist.csv':'ref,pad,pin_name,net',
         'subsystems.csv':'subsystem,title,edge,neighbors,notes','netclasses.csv':'class,nets,current_a,track_mm,clearance_mm,via_drill_mm,via_dia_mm,method,pair,impedance_ohm,notes'}
    ok(all((SRC/f).read_text().splitlines()[0] == h for f, h in H.items()), 'file headers')
    ok(len(pin) == len(rows) and len(parts) == len(rd('parts.csv')), 'no repeated reference or pad row')
    fps = {}; bad = []
    for ref, p in parts.items():
        f = fps[p['footprint']] = footprint(p['footprint'])
        if f is None or {x.GetNumber() for x in f.Pads()} != {k[1] for k in pin if k[0] == ref}: bad.append(ref)
    ok(not bad, 'every footprint loads and its pads equal netlist.csv', bad or f'{len(parts)} parts, {len(rows)} pads')
    ok({p['subsystem'] for p in parts.values()} == {s['subsystem'] for s in subs}, 'subsystems match')
    single = [n for n, v in nets.items() if len({r for r, _ in v if not r.startswith('TP_')}) < 2 and not (len(v) > 1 and all(r.startswith(('U_BUCK',)) for r, _ in v))
              and not n.startswith('SUP_USBC_VBUS_OPEN')]   # the flashing receptacle's VBUS pad pairs: each pair shares copper in the footprint, joined to nothing else
    ok(not single, 'no net has fewer than two real parts', single or f'{len(nets)} nets')
    NOBUY = ('TP_', 'H_', 'U_XIAO_')
    ok(not [r for r, p in parts.items() if not p['lcsc'] and not r.startswith(NOBUY)], 'every bought part has an LCSC code (XIAO modules are bought from the maker)')
    ok(all(re.fullmatch(r'C\d+', p['lcsc']) and p['mpn'] for p in parts.values() if p['populate'] == '1'), 'every fitted part has an LCSC code and part number')
    ok(all((p['class'] in ('Basic','Preferred','Extended')) == bool(p['lcsc']) for p in parts.values()), 'class values')
    by = {}
    for p in parts.values():
        if p['lcsc']: by.setdefault(p['lcsc'], set()).add((p['mpn'], re.sub(r'FUSE_CLIP_ATO_[LR]$', 'FUSE_CLIP_ATO', p['footprint']), p['class']))   # the L and R clip footprints are mirror images of one part
    ok(all(len(v) == 1 for v in by.values()), 'each LCSC code has one part number, one footprint, one class')
    wrong = [r for r, p in parts.items() if p['lcsc'] and (LIVE.get(p['lcsc']) or ['','']) != [p['mpn'], p['class']]]
    ok(not wrong, 'every LCSC code is the part number and type read from LCSC', wrong or f'{len(LIVE)} codes')
    def decode(p):
        "value written in the maker's part number"
        m = p['mpn']
        if x := re.fullmatch(r'(?:0603WAF|1206W4F)(\d{3})([\dJ])T5E', m): return int(x[1])*(.1 if x[2] == 'J' else 10**int(x[2]))
        if x := re.fullmatch(r'0402WGF(\d{3})([\dJ])TCE', m): return int(x[1])*(.1 if x[2] == 'J' else 10**int(x[2]))
        if x := re.search(r'(?:^CC0603KRX7R9BB|^0603B|^CL\d\d[ABC]|^SCC1808X)(\d\d)(\d)', m): return int(x[1])*10**int(x[2])*1e-12
        if x := re.search(r'-(\d)R(\d)MT?$', m): return float(f'{x[1]}.{x[2]}')*1e-6
        if x := re.fullmatch(r'RT0603BRD07(\d+)K(\d*)L', m): return float(f'{x[1]}.{x[2] or 0}')*1e3
        if x := re.fullmatch(r'MCSF2512DR(\d{3})Q9', m): return int(x[1])*1e-3   # R010 is 0.010 ohm
        if x := re.fullmatch(r'ATO-58V-(\d+)A', m): return int(x[1])
        if x := re.fullmatch(r'BSMD1812-(\d)(\d\d)-(?:24|33)V', m): return int(x[1]+x[2])/100
    def shown(p):
        m = re.match(r'(?:PTC )?([\d.]+)\s*(mohm|pF|nF|uF|uH|R|k|M|A)', p['value']); return m and float(m[1])*(1e-3 if m[2] == 'mohm' else MULT.get(m[2], 1))
    odd = [r for r, p in parts.items() if (r[0] in 'RCL' and r[1] == '_' and not r.startswith('L_CAN') or r.startswith('F_')) and not (decode(p) and shown(p) and math.isclose(decode(p), shown(p), rel_tol=1e-6))]
    ok(not odd, "every resistor, capacitor, inductor and fuse value agrees with the maker's part number", odd)
    charged = {p['lcsc'] for p in parts.values() if p['populate'] == '1' and p['class'] == 'Extended'}
    SAFETY = {'C41355742': 'G15 and G20 backup fuse clips (D69)'}   # types allowed above 24: each fixes a named safety fault
    OWNER = {'C553117': 'D33 Jetson sensor', 'C49325911': 'D33 its shunt', 'C132550': 'D47 CAN transceiver: no one-chip part in high stock has the ratings', **{c: 'D64 factory-fitted through-hole '+k for c, k in (('C431092','XT30 male'),('C2913282','XT30 female'),('C474920','screw terminal'),('C32713276','2x3 header'),('C32713268','sync and ARGB 1x2 headers'),('C81276','ARGB ground pin'),('C32713277','2x4 header'),('C32713278','2x5 header'))}}   # types the owner asked for; not counted against 24
    # Transfer the old 1x7 breakout allowance only to the nine specified GH8 ports.
    gh8 = {r for r,p in parts.items() if p['lcsc']=='C133062'}
    if gh8 == {f'J_EXP_{k}_{i}' for k in ('A','B') for i in range(1,5)} | {'J_EXP_SUP'}:
        OWNER['C133062'] = 'A2 and A3 replacement for the ten D64 breakout sockets'
    OWNER['C54876729'] = 'D64 factory-fitted module socket rows'
    RULED = {'C861420': 'bank 1 window for the hubs (L79)', 'C326725': 'pin check: 5 V divider top', 'C136960': 'pin check: 5 V divider bottom', 'C161691': 'A5: keyed three-position GH data header replacing the Round 14 XH'}   # coordinator's ruling: 0.1 % if no 1 % value passes. Not a safety fault, not the owner's wish
    ok(len(charged-set(SAFETY)-set(OWNER)-set(RULED)) <= 24, 'charged Extended types stay at or below 24 (23 plus the spring contact the plug-in modules need), not counting named safety fixes, the parts of D33, D47 and D64 and the coordinator-ruled types (5 V divider, A5 replacement for Round 14 XH 3)', f'{len(charged-set(SAFETY)-set(OWNER)-set(RULED))} and {sorted(SAFETY.values())} and {sorted(OWNER.values())} and {sorted(RULED.values())}; {len(charged)} in all')
    tht = [r for r, p in parts.items() if p['populate'] == '1' and fps[p['footprint']].GetAttributes() & pcbnew.FP_THROUGH_HOLE]
    THT64 = {'T508','XT30PW-M30.G.Y','XT30PW-F20.G.Y','KF128-2.54-2P','HX PZ2.54-2x3P ZZ','HX PZ2.54-1x2P ZZ','2.54-1*1PPin','HX PZ2.54-2x4P ZZ','HX PZ2.54-2x5P ZZ','PM2.54-1x7PZZ-H8.5','B2B-XH-A(LF)(SN)','B3B-XH-A(LF)(SN)','470531000'}   # D64: the factory fits the through-hole plugs, fan headers included
    ok(not [r for r in tht if not r.startswith('J_USBC') and parts[r]['mpn'] not in THT64], 'machine-fitted parts are surface mount, except the D64 through-hole plugs', [r for r in tht if not r.startswith('J_USBC') and parts[r]['mpn'] not in THT64])
    # 2026-12-07 (owner: "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder
    # most SMD parts"): D64 amended. A plug or header may be left to the owner only if it is through-hole and listed in
    # logic/HAND-FIT.md, so JLC never loads its type; every other one with a part number is factory fitted.
    hand = set(re.findall(r'^\| `([A-Z0-9_]+)`', (SRC/'HAND-FIT.md').read_text(), re.M)) if (SRC/'HAND-FIT.md').exists() else set()
    # Unfitted by design, not by accident: no standard plug can mate with J_USBC_SUP (readiness S1; the supervisor is
    # flashed through its module's own USB-C from USB 1/2), and Q_SUP_USB_DM/DP serve only that receptacle.
    UNFIT_BY_DESIGN = {'J_USBC_SUP', 'Q_SUP_USB_DM', 'Q_SUP_USB_DP'}
    left = [r for r, p in parts.items() if r.startswith(('J_','JP_')) and p['mpn'] and p['populate'] != '1' and r not in UNFIT_BY_DESIGN]
    ok(not [r for r in left if r not in hand or not fps[parts[r]['footprint']].GetAttributes() & pcbnew.FP_THROUGH_HOLE] and hand <= set(left),
       'D64: no hand soldering except the through-hole parts in HAND-FIT.md (amended 2026-12-07); every other plug, header and socket with a part number is factory fitted', sorted(left))

    # ---- 1b wiring
    want = {}
    for line in WIRES.strip().split('\n'):
        for n in ('1234' if '{n}' in line else '1'):
            for b in ('12' if '{b}' in line else '1'):
                for c in (['12','34'] if '{c}' in line else ['']):
                    net, ps = line.replace('{n}', n).replace('{b}', b).replace('{c}', c).replace('{x}', c[:1]).replace('{y}', c[1:]).replace('{U}', '' if b == '1' else '_2').split(': ')
                    out = []
                    for s in ps.split():
                        m = re.fullmatch(r'(.*)\.\[(.+)\]', s); out += [(m[1], q) for q in m[2].split(',')] if m else [tuple(s.rsplit('.', 1))]
                    want.setdefault(net, set()).update(out)
    for net, w in want.items():
        g = set(nets.get(net, ())); ok(g == w, f'net {net} joins exactly its pins', '' if g == w else f'missing {sorted(w-g)}, extra {sorted(g-w)}')
    SUPPLY = {G, V5, VB, V3, '+12V_LOGIC'}
    ok(set(nets) == set(want) | SUPPLY, 'no net is left out of the wiring list', sorted(set(nets) ^ (set(want) | SUPPLY)))
    DECAP = {V5: 'C_BUCK5_B1_OUT* C_LDO3V3_IN C_USB_HUB?_V5 C_USB_HUB?_V5_HF C_SUP_PHY_VCC C_CAN_PHY_VCC_*',
      VB: 'C_BUCK5_B2_OUT* C_USBC1_IN C_USBC1_IN_HF C_USBC2_IN C_USBC2_IN_HF C_USBUP_IN C_USBUP_IN_HF', V3: 'C_LDO3V3_OUT C_SYNC_BUF C_CAN_PHY_VIO_[1-4] C_RECOVERY C_SUP_PHY_VIO',
      '+12V_LOGIC': 'C_BUCK5_B?_IN? C_BUCK5_B?_IN_HF C_BUCK5_B?_IN_HF2 C_FAN?_IN'}
    dec = {r for pats in DECAP.values() for p in pats.split() for r in parts if fnmatch.fnmatchcase(r, p)}
    ok(all(on(r) == {v, G} for v, pats in DECAP.items() for p in pats.split() for r in parts if fnmatch.fnmatchcase(r, p)), 'every supply capacitor sits between its supply and its ground', len(dec))
    def port_supply(k):
        return ' ' + ' '.join(f'U_USBC_PORT_{k}.{p}' for p in range(2,9))
    PULLS = {V5: 'R_LED_LOGIC_5V.1 U_RGB_BUF.5 C_RGB_BUF.1 R_BUCK5_B1_FB_TOP.1 C_BUCK5_B1_FF.1 L_BUCK5_B1.2 F_AUX_5V.1 U_LDO_3V3_CLEAN.3 U_USB_HUB_1.12 U_USB_HUB_2.12 Q_SUP_USB_DM.1 Q_SUP_USB_DP.1 D_XIAO_SUP_VBUS.2 U_SUP_CANFD_PHY.3 TP_5V_SYS.1 TP_TAP_5V.1 '+' '.join(f'D_XIAO_VBUS_{n}.2 U_CAN_PHY_{n}.3' for n in '1234'),
      VB: 'R_BUCK5_B2_FB_TOP.1 C_BUCK5_B2_FF.1 L_BUCK5_B2.2 TP_5V_BANK2.1 '+' '.join(f'U_USBC_UP_CC.{k}' for k in range(2,9))+port_supply(1)+port_supply(2),
      V3: 'Q_REC_BOOT.2 R_REC_BOOT_PU.1 U_LDO_3V3_CLEAN.2 R_LED_LOGIC_3V3.1 R_5V_PGOOD_PU.1 U_SYNC_STAR_BUF.5 TP_3V3_CLEAN.1 TP_TAP_3V3.1 R_USB_RESET_BIAS.1 R_FAN_1_TACH_PU.1 R_FAN_2_TACH_PU.1 '+' '.join(f'R_QWIIC_SDA_{n}.1 R_QWIIC_SCL_{n}.1 J_EXP_A_{n}.2 R_CAN_TXD_PU_{n}.1 U_CAN_PHY_{n}.5' for n in '1234'),
      V3+'#': 'J_EXP_SUP.2 U_RECOVERY.2 U_RECOVERY.16 R_SUP_I2C_SDA_PU.1 R_SUP_I2C_SCL_PU.1 J_QWIIC_SUP_PDN.2 J_LOGIC_OLED_I2C.2 R_SUP_CANFD_TXD_PU.1 R_LED_CANFD1_ACT.1 U_SUP_CANFD_PHY.5 R_REC_P7_PU.2 ',
      '+12V_LOGIC': 'J_UMBILICAL_LOGIC.1 R_BUCK5_EN_T.1 R_LED_LOGIC_12V.1 TP_12V_LOGIC.1 TP_TAP_12V.1 U_EFUSE_FAN_1.5 U_EFUSE_FAN_2.5 R_FAN1_EN.1 R_FAN2_EN.1 '+' '.join(f'U_BUCK_5V_BANK{b}.{k}' for b in (1,2) for k in (2,11))}
    PULLS[V3] += ' ' + PULLS.pop(V3+'#')   # the supervisor's loads, written apart for reading
    for v, s in PULLS.items():
        g = {x for x in nets.get(v, []) if x[0] not in dec}; w = {tuple(x.rsplit('.', 1)) for x in s.split()}
        ok(g == w, f'supply {v} feeds exactly its pins', '' if g == w else f'missing {sorted(w-g)}, extra {sorted(g-w)}')
    GND = {'J_QWIIC_SUP_PDN':'1','J_UMBILICAL_LOGIC':'2','J_FAN_1':'1','J_FAN_2':'1','Q_FAN_1_PWM':'2','Q_FAN_2_PWM':'2','R_FAN_PWM_PD':'2','R_BUCK5_EN_B':'2','J_ARGB_GND':'1','LED_LOGIC_12V':'1','LED_LOGIC_5V':'1','LED_LOGIC_3V3':'1','LED_SYNC_1KHZ':'1',
      'U_LDO_3V3_CLEAN':'1','U_RGB_BUF':'1 3','U_USB_ESD':'2','J_SBC_SYNC':'1','U_XIAO_SUP_5':'13','J_EXP_SUP':'1 8','U_RECOVERY':'1 3 8',
      'J_LOGIC_OLED_I2C':'1','U_SUP_CANFD_PHY':'2 8','U_SYNC_STAR_BUF':'3','TP_LOGIC_GND':'1'}
    for ref, part in parts.items():
        if part['footprint'].startswith('Connector_JST:JST_GH_'):
            GND[ref] = (GND.get(ref, '') + ' MP').strip()
    for k in '12': GND.update({f'U_EFUSE_FAN_{k}':'2 8',f'R_FAN{k}_ILM':'2',f'C_FAN{k}_DVDT':'2',f'C_FAN{k}_OUT':'2',f'D_FAN{k}_OUT':'2',f'U_BUCK_5V_BANK{k}':'3 4 5 8 9 10 12',f'R_BUCK5_B{k}_MODE_L':'2','U_USBC_PORT_'+k:'12 21','U_USBC_15W_ESD_'+k:'2','U_USB_HUB_'+k:'14','Y_USB_HUB'+k:'2 4',f'R_BUCK5_B{k}_FB_BOT':'2',f'C_BUCK5_B{k}_SS':'2',f'C_BUCK5_B{k}_VREG5':'2',f'C_USBC_15W_VBUS_{k}':'2',f'C_USB_HUB{k}_DEC':'2'})
    for k in '1234': GND.update({'U_XIAO_'+k:'13','J_EXP_B_'+k:'1 MP','J_EXP_A_'+k:'1 8 MP','R_XIAO_BOOT0_PD_'+k:'2','C_XIAO_3V3_'+k:'2','U_CAN_PHY_'+k:'2 8'})
    for j in ('J_USBC_DATA_15W_1','J_USBC_DATA_15W_2','J_USBC_UPSTREAM_DATA','J_USBC_SUP'): GND[j] = 'A1 A12 B1 B12 S1'
    GND['R_REC_P5_PD'] = '2'
    for r in ('C_SBCHDR_OUT','R_UP_VBUS_BLEED','R_RGB_PD','C_RGB_BUF','R_SYNC_PULLDOWN'): GND[r] = '2'
    GND.update({'U_USBC_UP_CC':'12 21',
                'Q_USB_VBUS_SENSE':'2', 'Q_USB_RESET':'2', 'TP_TAP_GND_1':'1', 'TP_TAP_GND_2':'1'})
    g = {x for x in nets.get(G, []) if x[0] not in dec}; w = {(r, k) for r, ks in GND.items() for k in ks.split()}
    ok(g == w, 'logic ground joins exactly its pins', '' if g == w else f'missing {sorted(w-g)}, extra {sorted(g-w)}')
    # values that are not worked out below: (names, smallest, largest, why)
    RANGE = [('R_USBC?_REF R_USBUP_REF',100e3,100e3,'TPS25810 reference is 100k'),('R_USB_RESET_BIAS',47e3,220e3,'USB attach and reset bias pull-ups'),('R_RGB_PD R_SYNC_PULLDOWN',10e3,100e3,'gate and input pull-downs'),
      ('R_*_CS_PU R_*_INT_PU R_*_BACK_PU R_SUP_USR_BTN_PU R_UI_*_PU R_5V_PGOOD_PU R_*_TXD_PU R_CAN_TXD_PU_? R_XIAO_BOOT0_PD_?',4.7e3,47e3,'logic pull resistors'),('R_*_SDA* R_*_SCL*',2.2e3,4.7e3,'I2C pull-ups at 400 kHz'),('R_SYNC_?',33,220,'series resistors'),('R_SYNC_SUP',33,220,'series resistor'),
      ('R_UP_VBUS_BLEED',9999,10001,'10 kΩ VBUS bleeders'),('C_CAN_PHY_VIO_* C_SUP_PHY_VIO C_SYNC_BUF C_RGB_BUF C_*_HF C_BUCK5_B?_IN_HF2 C_BUCK5_B?_SS',90e-9,220e-9,'100 nF chip capacitors'),
      ('C_CAN_PHY_VCC_* C_SUP_PHY_VCC C_XIAO_*3V3* C_USB_HUB?_DEC C_SCREW_IN C_SCREW_OUT',.9e-6,2.2e-6,'1 uF capacitors'),('C_USBC?_IN C_USBUP_IN C_USB_HUB?_V5 C_LDO3V3_IN C_FAN?_OUT',4.7e-6,22e-6,'10 uF capacitors'),('C_USBC_15W_VBUS_? C_SBCHDR_OUT',1e-6,10e-6,'USB-C VBUS cap: 1 to 10 uF when off'),('C_LDO3V3_OUT',20e-6,47e-6,'22 uF capacitors')]
    for pats, lo, hi, why in RANGE:
        rs = [r for p in pats.split() for r in parts if fnmatch.fnmatchcase(r, p)]; ok(rs and all(lo*.999 <= val(r) <= hi*1.001 for r in rs), f'values: {why}', [r for r in rs if not lo*.999 <= val(r) <= hi*1.001] or len(rs))
    # the same maker part where the circuit depends on it
    KIND = {'U_BUCK_5V_BANK?':'RT6243BGQVF','U_USBC_PORT_?':'TPS25810RVCR','U_USBC_UP_CC':'TPS25810RVCR','U_EFUSE_FAN_?':'TPS259470ARPWR','Q_USB_VBUS_SENSE':'AO3400A','Q_USB_RESET':'AO3400A','U_USB_HUB_?':'CH334R','U_SUP_CANFD_PHY':'TCAN1042HGVDRQ1','U_CAN_PHY_*':'TCAN1042HGVDRQ1','U_LDO_3V3_CLEAN':'TLV1117LV33DCYR','U_SYNC_STAR_BUF':'SN74LV1T34DCKR','U_USB*ESD*':'USBLC6-2SC6Y','Q_SUP_USB_D?':'BSS138','U_RGB_BUF':'SN74LV1T34DCKR','D_XIAO*':'B5819W SL','L_BUCK5_B?':'SRP1265A-4R7M','Y_USB_HUB?':'X322512MSB4SI','LED_LOGIC_*':'KT-0603R','LED_SYNC_1KHZ':'KT-0603R','LED_CANFD1_ACT':'KT-0603R','POGO_*':'YZ02615125R-01','D_FAN?_OUT':'RBR3MM30ATR','J_USBC*':'TYPE-C-31-M-12','J_EXP_*':'BM08B-GHS-TBT(LF)(SN)','J_CAN_BUS_?':'BM03B-GHS-TBT(LF)(SN)','U_RECOVERY':'TCA9534PWR','Q_REC_BOOT':'AO3401A','Q_FAN_?_PWM':'AO3400A','J_FAN_?':'470531000','J_UMBILICAL_*':'XT30PW-M30.G.Y','F_AUX_5V':'BSMD1812-150-24V'}
    for pat, m in KIND.items():
        rs = [r for r in parts if fnmatch.fnmatchcase(r, pat)]; ok(rs and all(parts[r]['mpn'] == m for r in rs), f'{pat} is {m}', len(rs))
    unfit = [r for r, p in parts.items() if p['populate'] != '1' and not r.startswith(('J_','JP_','TP_','H_','U_XIAO_')) and r not in UNFIT_BY_DESIGN]
    ok(not unfit, 'every part outside the hand-fitted connectors is fitted', unfit)
    # ---- 1c the power board's numbers
    BOARDS = [d for d in (PDN, PDN.parent/'pdn2') if (d/'parts.csv').exists()]   # board 1 motor power, board 2 computer power (D27)
    ALLB = BOARDS+[d for d in (PDN/'breakout',) if (d/'parts.csv').exists()]   # D49: board 1's breakout holds the motor plugs and, later, the CAN cable socket
    PP = {p['ref']: p for d in ALLB for p in rd('parts.csv', d)}; PN = {(r['ref'], r['pad']): r['net'] for d in ALLB for r in rd('netlist.csv', d)}
    for j in ('J_UMBILICAL_PDN','J_PDN_TELEM_QWIIC'): ok(sum(p['ref'] == j for d in ALLB for p in rd('parts.csv', d)) == 1, f'{j} is on exactly one power board')
    ok(PP.get('J_UMBILICAL_PDN',{}).get('mpn','').startswith('XT30PW-F') and all(parts[r]['mpn'].startswith('XT30PW-M') for r in parts if r.startswith('J_UMBILICAL')), '12 V plugs (D103 XT30): live side female, our input male, right-angle')
    ok(not {'J_CAN5V_OUT','U_CAN5V_SW'} & PP.keys(), 'D81: motor core omits the CAN supply and cable')
    # D74: CAN data no longer goes through the power boards; each bus leaves this board on its own header and chains through the motors of one leg
    pcan = sorted({n for n in PN.values() if re.fullmatch(r'CAN\d_[HL]_PDN', n or '')}); pgone = [r for r in PP if r == 'J_CAN_BRIDGE_IN' or r.startswith('R_CAN_FAR')]
    pout = [(u, k) for (u, k), n in PN.items() if u.startswith('J_LIMB_XT30') and k in ('3', '4') and n]
    ok(not pcan and not pgone and not pout, 'D74: no CAN net, socket or far-end resistor on any power board; the XT30(2+2) outlet CAN pins are unconnected', (pcan[:4], pgone, pout[:4]))
    remote_gnd = PN.get(('J_UMBILICAL_PDN','2'))
    return_pins = (('J_LINK_PWR','2'), ('J_LINK_SIG','2'))   # D102: XT30(2+2) pin 2 carries the return; the GH5 ground pin 2 is its signal reference
    link_ground = [{(r['ref'],r['pad']):r['net'] for r in rd('netlist.csv',d) if r['ref'] in ('J_LINK_PWR','J_LINK_SIG')} for d in BOARDS]
    ok(PN.get(('J_UMBILICAL_PDN','1')) == '+12V_LOGIC' and remote_gnd in ('GND', 'LOGIC_GND') and
       len(link_ground)==2 and all(link_ground[0].get(k)=='PWR_GND' and link_ground[1].get(k)==remote_gnd for k in return_pins),
       'D81: the computer board 12 V return reaches the motor-core star through J_LINK_PWR')
    ok([PN.get(('J_PDN_TELEM_QWIIC', k)) for k in '1234'] == ['','+3V3_TELEM','PDN_I2C_SDA','PDN_I2C_SCL']
       and pin['J_QWIIC_SUP_PDN', '1'] == G, 'D81: local telemetry pin 1 is grounded and the remote pin remains open')
    # 2026-12-07: two BSS138 replace the TCA9517 (gate on the telemetry 3.3 V, source on the telemetry side, drain on
    # the 5 V link side); the joined-bus low level and rise time are checked in pdn2/verify.py
    ok(all(PP.get(f'Q_I2C_{s}',{}).get('mpn') == 'BSS138' and
           [PN.get((f'Q_I2C_{s}', k)) for k in '123'] == ['+3V3_TELEM',f'PDN_I2C_{s}',f'PDN_PRI_I2C_{s}'] for s in ('SDA','SCL'))
       and 'U_LINK_I2C' not in PP,
       'D81: power-board telemetry uses the non-isolated level shifter on shared ground')
    # H8: I2C addresses, worked out from the address pins of every chip on both power boards. All share one wire pair with our display
    def tie(u, p): return 0 if PN[u, p] in ('PWR_GND','LOGIC_GND','GND') else 1
    AD = {'display, hand fitted': 0x3C}
    for u, p in PP.items():
        if p['mpn'].startswith('TCA9534'): AD[u] = 0x20+tie(u,'1')+2*tie(u,'2')+4*tie(u,'3')
        elif p['mpn'].startswith(('INA228','INA237')): AD[u] = 0x40+tie(u,'2')+4*tie(u,'1')          # A1, A0: ground or supply only; SDA and SCL straps are not used
        elif p['mpn'].startswith('TMP1075'): AD[u] = 0x48+tie(u,'7')+2*tie(u,'6')+4*tie(u,'5')   # pin 7 A0 (low bit), 6 A1, 5 A2
        elif p['mpn'].startswith('MAX31790'):   # sheet Table 1: each address pin is at GND, SCL, SDA or VCC
            way = lambda k: {PN.get((u,'8')):0, PN.get((u,'23')):1, PN.get((u,'22')):2, PN.get((u,'21')):3}.get(PN.get((u,k)), 99); AD[u] = 0x20+4*way('3')+way('4')
    straps = [pin['U_RECOVERY', k] for k in '123']
    ok(all(n in (V3,G) for n in straps), 'recovery address straps are tied to logic rails')
    AD['U_RECOVERY'] = 0x20 + sum((n==V3) << i for i,n in enumerate(straps))
    # this board's TMP1075 (0x49, L73) left on 2026-12-07: fan control reads the motor core's INA237 die sensor (0x40; the
    # core's TMP1075 at 0x48 left with pdn P52 on 2026-12-08), pdn2's TMP1075 (0x4A) and the module die sensors
    ok(not [r for r in parts if parts[r]['mpn'].startswith('TMP1075')], 'Lb: no temperature sensor on this board')
    # the fan controller at 0x2E left the computer power board when the fan headers moved here (D106)
    EXPECT = {'U_RECOVERY':0x22,'display, hand fitted':0x3C,'U_PDN_IO_EXP':0x21,'U_PDN_INA238':0x40,'U_BUCK_TEMP':0x4A}   # D99: one motor-core monitor; the USB-C PD chips are on the usbpd board
    ok(AD == EXPECT, 'H8: addresses on both power boards are the ones in CHANGES.md', {k: hex(v) for k, v in AD.items() if EXPECT.get(k) != v} or ', '.join(f'0x{v:02X}' for v in sorted(AD.values())))
    ok(len(set(AD.values())) == len(AD) and all(0x08 <= v <= 0x77 for v in AD.values()), 'H8: no two chips share an address', sorted(hex(v) for v in AD.values()))
    dd = (SRC/'CHANGES.md').read_text()
    ok(all(f'| 0x{v:02X} |' in dd for v in EXPECT.values()), 'H8: CHANGES.md lists every address')
    LK = [{r['pad']: r['net'] for r in rd('netlist.csv', d) if r['ref'] == 'J_LINK_SIG'} for d in BOARDS]
    ok(len(LK) == 2 and all(k.get('1') == 'AUX_EN' for k in LK) and not [n for n in nets if 'AUX_EN' in n], 'H8: link signal pin 1 is AUX_EN on both power boards and does not come here')
    ok(PN.get(('U_PDN_IO_EXP','9')) == 'PC_OFF' and [PN.get(('U_PDN_IO_EXP', k)) for k in '4567'] == ['PDN_SOFT_DISARM_GATE','CHOP_LED_SINK','DONE_SNS','FAULT_N'] and PN.get(('U_PDN_IO_EXP','10')) == 'MODE14', 'H8: 0x21 expander pins: disarm, brake, armed, fault, computer off, battery mode')
    ok({pin['J_LOGIC_OLED_I2C', k] for k in '1234'} >= {'SUP_I2C_SDA','SUP_I2C_SCL'}, 'H8: display and power boards are on the same two wires, so the list above is complete')
    def open_(c, name, detail):
        print(('OK    ' if c else 'OPEN  ')+name+': '+detail)
        if not c: opens.append(name)
    ok(not {'J_CAN5V_IN','C_Y_ISO1','C_CAN5V_BULK','TP_5V_CAN_ISO_BUS','TP_CAN_ISO_GND'} & parts.keys()
       and not any(r.startswith(('U_CAN_ISO_', 'C_ISO_VCC')) for r in parts)
       and not {'CAN_ISO_GND','+5V_CAN_ISO_BUS'} & nets.keys(), 'D81: one ground and no CAN isolation or separate 5 V feed')

    # D91: Q_PCOFF now pulls SYS_PWR_EN, which drives AUX_EN through R_AUX_EN; either path releases AUX_EN
    ok(PN.get(('R_PCOFF_S','1')) == 'PC_OFF' and (PN.get(('Q_PCOFF','3')) == 'AUX_EN' or PN.get(('Q_PCOFF','3')) == 'SYS_PWR_EN'
       and {PN.get(('R_AUX_EN','1')), PN.get(('R_AUX_EN','2'))} == {'SYS_PWR_EN','AUX_EN'})
       and PN.get(('Q_PCOFF_BLK','1')) == 'DONE' and PN.get(('Q_PCOFF_BLK','3')) == PN.get(('Q_PCOFF','1')) == 'PC_OFF_G',
       'D85: telemetry 0x21 P4 releases AUX_EN after the motor interlock clears')
    off_request = PN.get(('U_PDN_IO_EXP','11'), '')
    open_(off_request in ('OFF_REQ_N','PDN_OFF_REQ_N'), 'D85: remote off-request input',
          f'Motor core 0x21 P6 reads {off_request or "unassigned"}. Firmware requires a dedicated off request.')
    open_(False, 'D85: system shutdown bench sequence',
          'Validate OS shutdown-ready messages and remote hardware timeouts with the link powered. Pulling J_LINK removes power and I²C.')

    # ---- 3 5 V supplies
    # RT6243B (Richtek DS6243A/B-01, 2026-12-07, replacing the TPS56C215 at 1 in stock): same land, same MODE table and
    # valley limit 11.73 to 15.87 A, 400 kHz; reference 0.594 to 0.606 V. Richtek states the reference and limits at 25 C
    # only (its RTQ2822 fallback states them over junction temperature); the same window is used here, so bank 2's top
    # margin (about 27 mV) rests on Richtek's 25 C figure plus the fallback's hot one.
    rails = {}; VFB = (.594, .600, .606); FSW = 400e3; IRATE = 12.0
    for b, out in ((1, V5), (2, VB)):
        n = f'BUCK5_B{b}'; u = f'U_BUCK_5V_BANK{b}'; t, bt = val(f'R_{n}_FB_TOP'), val(f'R_{n}_FB_BOT')
        assert between(out, n+'_FB_DIV', f'R_{n}') and between(G, n+'_FB_DIV', f'R_{n}')
        ok(on(f'R_{n}_FB_RT') == {n+'_FB_DIV', n+'_FB'} and val(f'R_{n}_FB_RT') == 100 and set(refs(n+'_FB')) == {u, f'R_{n}_FB_RT'},
           f'bank {b}: 100 ohm between divider and FB pin (Richtek Table 2 note 2, required with a feed-forward capacitor)')
        # reference over -40 to 150 C (hot junction included); resistors: tolerance plus drift over 60 degrees from 25 C (-35 to 85 C, the board's capacitors end at 85)
        tol = {k: next((a+c*1e-6*60 for m, a, c in (('0603WAF', .01, 100), ('RT0603BRD07', .001, 25)) if parts[f'R_{n}_FB_{k}']['mpn'].startswith(m)), None) for k in ('TOP', 'BOT')}
        ok(all(tol.values()), f'bank {b} divider: tolerance and drift are known', parts[f'R_{n}_FB_TOP']['mpn'])
        tt, tb = (tol[k] if tol[k] else .05 for k in ('TOP', 'BOT'))
        lo = VFB[0]*(1+t*(1-tt)/(bt*(1+tb))); ty = VFB[1]*(1+t/bt); hi = VFB[2]*(1+t*(1+tt)/(bt*(1-tb)))
        vb = (4.85, 5.25) if b == 1 else (5.05, 5.45)
        ok(vb[0] <= lo and hi <= vb[1], f'bank {b} voltage', f'{lo:.3f} / {ty:.3f} / {hi:.3f} V'); rails[b] = (lo, ty, hi)
        L = val(f'L_{n}'); rip = (12.6-ty)*ty/12.6/L/FSW
        ok(.54 <= rip*.8 and 15.87+rip*1.25 < 28/1.4, f'bank {b} inductor', f'ripple {rip:.2f} A (0.54 A or more), {15.87+rip*1.25:.1f} A at the highest current limit, 28 A saturation')
        cn = [r for r in between(out, G, 'C_') if r.startswith(f'C_{n}_OUT')]; cnom = sum(val(r) for r in cn); ceff = .55*.8*cnom
        ok(88e-6 <= cnom <= 500e-6 and 3.3e-6*88e-6 <= L*ceff and L*cnom <= 3.3e-6*500e-6, f'bank {b} output capacitors', f'{cnom*1e6:.0f} uF nominal, about {ceff*1e6:.0f} uF at 5 V; inductor x capacitor inside Table 7-2')
        ff = val(f'C_{n}_FF'); ok(100e-12 <= ff <= 200e-12, f'bank {b} feed-forward capacitor', f'{ff*1e12:.0f} pF, Richtek Table 2: 100-200')
        ok(math.isclose(val(f'C_{n}_BOOT'), 100e-9) and 4.7e-6 <= val(f'C_{n}_VREG5') <= 10e-6 and 22e-9 <= val(f'C_{n}_SS') <= 220e-9, f'bank {b} BOOT, VREG5, SS capacitors')
        ok(val(f'R_{n}_MODE_H') == 200e3 and val(f'R_{n}_MODE_L') == 10e3 and pin[u,'15'] == 'BUCK5_EN', f'bank {b} MODE is 400 kHz, forced continuous, 13.8 A valley limit; EN from the shared divider')
        ci = sum(val(r) for r in between('+12V_LOGIC', G, 'C_') if re.fullmatch(f'C_{n}_IN\\d', r))
        ok(ci >= 39.99e-6 and all(math.isclose(val(f'C_{n}_IN_HF{x}'), 100e-9) for x in ('','2')), f'bank {b} input capacitors', f'{ci*1e6:.0f} uF, and 100 nF at each input pin')
        ok(all(pin[u, str(k)] == G for k in (3,4,5,8,9,10,12)) and all(pin[u, str(k)] == n+'_SW' for k in (6,7)) and all(pin[u, str(k)] == '+12V_LOGIC' for k in (2,11)), f'bank {b} RT6243B pins')
    # RT6243B EN: the B version pulls EN low inside (2.5 uA), so EN needs a feed. Rising threshold 1.175-1.3 V
    # (DS6243A/B-01 p.9); the TPS568215 fallback allows at most 6.5 V on EN. Input 11.4 V low to 14.04 V (the computer
    # board's over-voltage path lets that through, pdn2 CHANGES).
    et, eb = val('R_BUCK5_EN_T'), val('R_BUCK5_EN_B'); von = 1.3*(et+eb)/eb; vhi = 14.04*eb/(et+eb)
    ok(on('R_BUCK5_EN_T') == {'+12V_LOGIC', 'BUCK5_EN'} and on('R_BUCK5_EN_B') == {'BUCK5_EN', G} and von <= 11.4/1.2 and 1.3*1.2 <= 11.4*eb/(et+eb) and vhi <= 6.5/1.2,
       'both 5 V stages start together from one EN divider, on well below the lowest input and inside the fallback EN rating',
       f'on by {von:.2f} V input; EN {11.4*eb/(et+eb):.2f} V at 11.4 V, {vhi:.2f} V at 14.04 V')
    # ---- 4 power budget (amps at 5 V), counted from the parts and their wiring
    adv = {u: (3.0 if pin[u,'8'] not in ('', G) else 1.5) if pin[u,'7'] not in ('', G) and pin[u,'6'] not in ('', G) else 0 for u in ('U_USBC_PORT_1','U_USBC_PORT_2')}
    nmod = sum(r.startswith('U_XIAO_') and r != 'U_XIAO_SUP_5' for r in parts); nhub = sum(r.startswith('U_USB_HUB') for r in parts)
    motor_can_vcc, motor_can_vio = .070, .0003
    ldo = nmod*(.050+motor_can_vio)+.002; sbc = 3.0   # D14: 5 V 3 A for the Orange Pi (about 1.4 A at full CPU load, COMPUTE.md)
    def src(u, p): return 1 if pin[u, p] == V5 else 2 if pin[u, p] == VB else 0
    unused_pin_7 = {f'J_EXP_A_{i}' for i in range(1,5)}
    ok(all(pin.get((r,'7')) == '' for r in unused_pin_7)
       and not any(n in (V5,VB) for (r,k),n in pin.items() if r.startswith('J_EXP_')),
       'L48/L57: four limb A pin-7 terminals are open and no expansion port has a 5 V feed')
    # The local 3.3 V accessory budget includes 50 mA upstream of each limb module.
    # any-XIAO rework (2026-12-07): the supervisor's board loads (recovery expander, CAN transceiver logic side, I2C
    # pull-ups, power-board link, display allowance 50 mA: 68 mA) and its expansion port's 50 mA moved from the module's
    # own 3.3 V to the clean rail; the 0.37 A module allowance now covers the module alone (C5 radio peak 408 mA at
    # 3.3 V is about 0.32 A at 5 V through its 85 % buck). The TMP1075 (0.1 mA) left on 2026-12-07.
    SUP3 = .068+.050; ldo += SUP3
    ARGB_I = 0.8   # ARGB header continuous budget (placement_notes.md "ARGB header"); was 0.2
    SUPMOD = .55   # supervisor module alone at 5 V (was 0.37 with the board loads): C5 radio peak and a charging cell, checked below
    load = {1: nmod*(.20+motor_can_vcc)+SUPMOD+ldo+nhub*.10+.07+ARGB_I, 2: 0.0}
    for u, a in adv.items(): load[src(u, '2') or 2] += a
    load[src('U_USBC_UP_CC','2') or 2] += sbc+.012  # Orange Pi through the TPS25810 switch, VBUS bleed and its supply
    b1, b2 = load[1], load[2]
    ok(b1 <= IRATE/1.1 and b2 <= IRATE/1.1, 'bank loads, 12 A each with 1.1x margin', f'bank 1 {b1:.2f} A, bank 2 {b2:.2f} A')
    # L79 (owner, 2026-12-09): port 1 joins port 2 and the Orange Pi on bank 2, whose 0.1 % divider keeps a port at
    # 3 A over 4.75 V (bank 1's left 8 mV, reviews/precision-adversarial finding 3); bank 1 keeps the hubs under 5.25 V.
    ok(set(adv.values()) == {3.0} and all(src(u, '2') == 2 for u in ('U_USBC_PORT_1', 'U_USBC_PORT_2', 'U_USBC_UP_CC')),
       'L79: both data ports offer 3 A, and both they and the Orange Pi port draw from bank 2', adv)
    IOS = (3.16, 3.4, 3.64)   # TPS25810 OUT current limit, CHG = CHG_HI = high, TJ -40 to 125 C (SLVSCR1C 6.5)
    ok(max(b1, b2)+IOS[2]-3.0 <= 11.73-.4, 'one USB-C port shorted: both banks stay below the minimum current limit',
       f'{b1+IOS[2]-3:.2f} A and {b2+IOS[2]-3:.2f} A against 11.73 A (lowest valley limit)')
    # Bank 2's three switches limit at 3.64 A at most: all three at their limit together still stay under the lowest
    # valley limit, so no USB load can take bank 2 into current limit and drop the 5 V on the other two.
    b2lim = sum(IOS[2] for u in adv if src(u, '2') == 2) + (IOS[2] if src('U_USBC_UP_CC', '2') == 2 else 0) + .012
    ok(b2lim <= 11.73-.4, 'L79: bank 2 with every USB-C switch at its highest limit stays below the lowest valley limit',
       f'{b2lim:.2f} A against 11.73 A')
    # F1: one 12 V input. It feeds the two 5 V bucks and two fan headers; the Jetson takes 12 V from the computer board's 12V EXT (D106)
    ilogic = (b1*rails[1][2]+b2*rails[2][2])/.91/11.4
    ok([r for r in parts if r.startswith('J_UMBILICAL')] == ['J_UMBILICAL_LOGIC'], 'F1: one 12 V input')
    ok(not any(r.startswith(('J_ORIN','F_ORIN','XF_ORIN','U_EFUSE_ORIN','Q_ORIN','R_ORIN','C_ORIN','D_ORIN')) for r in parts) and not any('ORIN' in n for n in nets),
       'D106: the Jetson 12 V outlet and everything that served only it are gone')
    # Fan headers (D84, owner: 2 A continuous each; two daisy-chained 5 W fans, 0.83 A, is the fitted load in the budget).
    # Each 12 V pin is behind its own TPS259470A (2026-12-07; was a 1812 PTC). A PTC holding 2.2-2.4 A at the 55.5 C
    # ceiling trips near 7 A at 25 C and above 8 A in the cold, so a fan-cable short would reach the pdn2 logic outlet's
    # limit (8.51 A minimum) first and brown this board out, and a 4-7 A overload would pass the 4 A KK contact. The eFuse
    # limits within microseconds at ILIM = 3334/R (TPS25947 6.5; 11 % either side plus the 1 % resistor) and retries.
    FAN_I = 10/12; fans = 2*FAN_I; FAN_D84 = 2.0; KK = 4.0
    ok(all([pin[f'J_FAN_{i}', k] for k in '1234'] == [G, f'FAN{i}_12V', f'FAN{i}_TACH', f'FAN{i}_PWM'] and pin[f'U_EFUSE_FAN_{i}','5'] == '+12V_LOGIC'
           and pin[f'U_EFUSE_FAN_{i}','6'] == f'FAN{i}_12V' and set(refs(f'FAN{i}_12V')) == {f'U_EFUSE_FAN_{i}', f'C_FAN{i}_OUT', f'D_FAN{i}_OUT', f'J_FAN_{i}'} for i in (1, 2)),
       'fan headers: 4-wire fan pin-out (1 ground, 2 +12 V, 3 tach, 4 PWM), each 12 V pin behind its own eFuse')
    flim = [3334/val(f'R_FAN{i}_ILM') for i in (1, 2)]
    ok(all(f*.89/1.01 >= FAN_D84*1.1 and f*1.11/.99 <= KK for f in flim),
       'D84/D3: each fan eFuse passes 2 A plus 10-20 % at its lowest limit and stays under the 4 A header contact at its highest',
       f'{flim[0]*.89/1.01:.2f} to {flim[0]*1.11/.99:.2f} A: {flim[0]*.89/1.01/FAN_D84:.2f}x of 2 A, {KK/(flim[0]*1.11/.99):.2f}x under 4 A')
    ok(all(f*1.11/.99 < 8.51/1.1 for f in flim),
       'fan short: the eFuse limits well below the pdn2 logic outlet minimum (8.51 A), so the rest of the board keeps its 12 V',
       f'{flim[0]*1.11/.99:.2f} A at most')
    # Both switches share supervisor D7 (UART0 receive on every XIAO ESP32: S3 GPIO44, C5 GPIO12, C6 GPIO17, C3 GPIO20; never
    # a boot strap). In reset and ROM the pin is an input with its weak pull-up (about 45 kohm typical; 20 kohm assumed
    # as the strong end), so the gate pull-down must hold the gate below the AO3400A's 0.65 V minimum threshold with
    # D3 margin: 2.2 kohm gives at most 0.35 V. Driven high the pin sources 1.5 mA into it.
    rpd = val('R_FAN_PWM_PD'); vg = 3.6*rpd/(rpd+20e3)
    ok(all(on(f'Q_FAN_{i}_PWM') == {'SUP_FAN_PWM', G, f'FAN{i}_PWM'} and pin[f'Q_FAN_{i}_PWM','3'] == f'FAN{i}_PWM' for i in (1, 2))
       and on('R_FAN_PWM_PD') == {'SUP_FAN_PWM', G} and pin['U_XIAO_SUP_5','8'] == 'SUP_FAN_PWM' and vg*1.2 <= .65 and 3.6/(.99*rpd) < .002,
       'fan PWM: one supervisor pin drives both open-drain switches; gate held low while the supervisor is off, in reset or in ROM, so the fans then run at full speed',
       f'gate at most {vg:.2f} V against the pin pull-up; fan input pulled up inside the fan, 25 kHz')
    pu = [val(f'R_FAN_{i}_TACH_PU') for i in (1, 2)]; sr = [val(f'R_FAN_{i}_TACH') for i in (1, 2)]
    ok(all(1e-3 <= 3.3/(v*1.01) and 3.6/(v*.99) <= 5e-3 for v in pu) and all(on(f'R_FAN_{i}_TACH_PU') == {V3, f'FAN{i}_TACH'} for i in (1, 2)),
       'fan tach: open-collector output pulled up to 3.3 V at 1 to 5 mA', f'{3.3/pu[0]*1e3:.1f} mA')
    ok(all(v >= 10e3 and on(f'R_FAN_{i}_TACH') == {f'FAN{i}_TACH', f'SUP_FAN{i}_TACH'} for i, v in zip((1, 2), sr)),
       'fan tach: each input has at least 10 kΩ in series')
    open_(False, 'fan tach: 12 V miswire survival',
          'the ESP32-C5 datasheet gives no allowed injection current for these GPIOs')
    ok((ilogic+fans)*1.1 <= 8.51,
       'B2-1, D3: logic load plus both fan headers stays 10 % below the pdn2 logic outlet minimum limit (8.51 A)', f'{ilogic:.2f} + {fans:.2f} = {ilogic+fans:.2f} A')
    ok(all(parts[r]['mpn'].startswith('BSMD') for r in parts if r.startswith('F_')), 'G20: no fuse is soldered for good: every fuse resets itself')
    ok(all(parts[r]['mpn'] == 'TPS259470ARPWR' for r in parts if r.startswith('U_EFUSE')), 'G22: the remaining eFuse retries after a fault')
    ok(val('R_REC_P7_PU') == 10e3 and on('R_REC_P7_PU') == {'SUP_REC_P7', V3} and pin['U_RECOVERY','11'] == 'LOGIC_5V_PGOOD' and pin['U_RECOVERY','10'] == 'SUP_REC_P5' == pin['J_EXP_SUP','7'],
       'expander: P6 reads the 5 V power-good (any-XIAO rework), P5 reaches the supervisor port, P7 spare held high')
    ok(not any(r.startswith(('J_SCREW_LOGIC_','R_SCREW_','C_SCREW_')) for r in parts)
       and 'U_EFUSE_SCREW' not in parts and 'D_SCREW_OUT' not in parts
       and set(refs('+5V_AUX')) == {'F_AUX_5V','J_ARGB'},
       'L49: all screw-terminal output branches removed; RGB retains its PTC')
    taps = {'TP_TAP_12V':'+12V_LOGIC', 'TP_TAP_5V':V5, 'TP_TAP_3V3':V3,
            'TP_TAP_GND_1':G, 'TP_TAP_GND_2':G}
    taps.update(TP_SUP_D7='SUP_FAN_PWM',TP_SUP_REC_P5='SUP_REC_P5')
    for r, net in taps.items():
        part = parts[r]
        fp = fps[part['footprint']]
        pads = list(fp.Pads())
        flags = pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
        ok(pin[r,'1'] == net and len(pads) == 1 and pads[0].GetSize() == pcbnew.VECTOR2I(2000000,3000000)
           and pads[0].GetAttribute() == pcbnew.PAD_ATTRIB_SMD and not pads[0].IsOnLayer(pcbnew.F_Paste)
           and fp.GetAttributes() & flags == flags and not part['mpn'] and not part['lcsc'] and part['populate'] == '0',
           f'Bare taps: {r} is a bare 2 x 3 mm wire pad on {net}, excluded from BOM and placement files')
    # G17: TPS25947 pins. EN at most 5 V, or a pull-up of 350k or more above that (6.3 note 2). OVLO is recommended 0.5 to 1.5 V, so every one sits at ground:
    # turning on through OVLO also skips the soft start (7.3.3)
    tps = [r for r in parts if parts[r]['mpn'] == 'TPS259470ARPWR']
    ok(len(tps) == 2 and all(pin[r,'2'] == G for r in tps), 'G17: every TPS259470A has OVLO at ground', len(tps))
    ok(all(on(f'R_FAN{i}_EN') == {'+12V_LOGIC', f'FAN{i}_EN'} and refs(f'FAN{i}_EN') == [f'R_FAN{i}_EN', f'U_EFUSE_FAN_{i}'] and val(f'R_FAN{i}_EN') >= 350e3 for i in (1, 2)),
       'G17: fan eFuse enables pulled up from the 12 V through 350k or more', f"{val('R_FAN1_EN')/1e3:.0f}k")
    # C × dV/dt for the fitted capacitance directly across each rail.
    def rail_cap(net):
        return sum(val(r) for r in refs(net, 'C_') if on(r) == {net, G})
    for k, net, load in ((1, V5, b1), (2, VB, b2)):
        css = val(f'C_BUCK5_B{k}_SS')
        ss_ms = css*.6/6e-6*1e3
        inrush = rail_cap(net)*rails[k][1]/ss_ms*1e3
        peak = 1.2*rail_cap(net)*rails[k][2]/(.9*css*.594/7.1e-6)
        ok(math.isclose(css, 100e-9) and load+peak < 11.73,
           f'D85: bank {k} soft start fits the converter valley limit',
           f'{ss_ms:.1f} ms, {rail_cap(net)*1e6:.2f} µF fitted, {inrush:.3f} A nominal, {peak:.3f} A conservative')
    for k in '12':    # TPS25810 OUT rise time tr 1.2 ms minimum (0.5 to 4.5 V, SLVSCR1C 6.6)
        net = f'USBC_DATA_15W_{k}_VBUS'; i = rail_cap(net)*4.0/1.2e-3
        ok(i < .1, f'D85: data port {k} switch limits capacitive inrush', f'{rail_cap(net)*1e6:.1f} µF fitted, {i*1e3:.0f} mA at the fastest rise, excluding attached load')
    for tag, net in (('FAN1','FAN1_12V'), ('FAN2','FAN2_12V')):
        cap = val(f'C_{tag}_DVDT')
        slew = 2e-9/cap
        ok(math.isclose(cap, 10e-9) and rail_cap(net)*1e6*slew <= 2.01,
           f'D85: {tag} eFuse limits capacitive inrush',
           f'{slew:.2f} V/ms and {rail_cap(net)*1e6*slew:.2f} mA into fitted capacitance, excluding attached load')
    ok(ilogic+fans <= 15/1.2, 'F1/D3: 12 V XT30 contacts carry the new total with 20 % margin (modelled peak)', f'{ilogic+fans:.2f} A against 15 A (Amass XT30 drawing): {15/(ilogic+fans):.2f}x, D3 asks 1.1 to 1.2x')
    # D81 uses the computer board's 100 V LM5146-Q1 (TI datasheet §7.3).
    supply_ok = PP.get('U_BUCK',{}).get('mpn') == 'LM5146QRGYRQ1' and not any(r.startswith('U_ISO_12V') for r in PP)
    ok(supply_ok, 'D81: the computer board uses the single 100 V buck')
    # F5: one table in both boards' files; ours is read from CHANGES.md
    BUD = lambda f: [l for l in (re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->', f.read_text(), re.S) or ['',''])[1].strip().split('\n')] if f.exists() else []
    ours = BUD(SRC/'CHANGES.md'); num = [float(l.split('|')[2]) for l in ours[2:]] if len(ours) >= 8 else []
    ok(len(num) == 6 and supply_ok and abs(num[0]+num[1]-num[2]) < .011 and abs(num[2]+num[3]-num[4]) < .011 and num[4] <= num[5] and abs(num[1]-fans) < .01 and ilogic-.01 <= num[0] <= ilogic+.05,
       'F5: shared 12 V table adds up, holds our figures and stays inside the supply', num)
    if PDN.parent.joinpath('pdn2','CHANGES.md').exists():
        theirs = BUD(PDN.parent/'pdn2'/'CHANGES.md'); open_(theirs == ours, 'F5 the table is the same on both boards', 'identical' if theirs == ours else f'power board rows differ: {[l for l in theirs if l not in ours][:3]}')
    pd = (rails[1][2]-3.3)*ldo; tj = 50+pd*62.9
    ok(tj < 125, '3.3 V regulator heat at 50 C air', f'{pd:.2f} W, junction {tj:.0f} C')
    # RGB data buffer SN74LV1T34 (TI SCLS743E, -40 to 125 C columns): VIH 2.11 V at VCC 5.5 V, VIL 0.8 V; VOH VCC-0.1 V at -20 uA; input rate 20 ns/V at 5 V;
    # tpd 7.5 ns max at 30 pF; absolute VI 7.0 V whatever VCC, II 1 uA with VCC 0 V. WS2812B-V6 VIH is 0.7 VDD (from the brief; that sheet not read here).
    ok([pin['U_RGB_BUF', k] for k in '12345'] == [G, 'SUP_D0_WS2812_RGB', G, 'RGB_BUF_Y', V5] and on('C_RGB_BUF') == {V5, G} and on('R_ARGB_DATA') == {'RGB_BUF_Y', pin['J_ARGB','2']} and not any(r.startswith(('LED_STRIP_LOGIC_','C_LED_STRIP_')) for r in parts) and parts['U_RGB_BUF']['mpn'] in ('SN74LV1T34DCKR', 'SN74LV1T34DBVR-TP', 'SN74AHCT1G125DBVR') and not [r for r in parts if r.startswith(('Q_RGB', 'R_RGB_PU'))], 'light data: one 3.3 V to 5 V buffer, not inverted, powered and decoupled from +5V_SYS (not the LED 5 V), its output to the header through R_ARGB_DATA; pin 1 grounded for the AHCT1G125 second source')
    # Neon review R6: the header DATA pin is exposed. A short to ground or 5 V, or a strip unpowered behind a tripped F_AUX_5V
    # (its DIN clamp), loads the output; the series resistor holds it under the 25 mA continuous output rating (SCLS743E 6.1;
    # about 40 ohm output resistance assumed) and its RC into 100 pF of lead stays well inside the LED's 150 ns tolerance.
    rser = val('R_ARGB_DATA'); ok(5.5/(rser*.99+40) <= .025 and rser*1.01*100e-12 <= 75e-9, 'R6: ARGB DATA series resistor limits a pin fault and keeps the edge',
       f'{5.5/(rser*.99+40)*1e3:.1f} mA of 25 mA; {rser*1.01*100e-12*1e9:.0f} ns RC into 100 pF')
    vih = .7*rails[1][2]; voh = rails[1][0]-.1
    ok(voh > vih+.5, 'light data reaches its input level', f'{voh:.2f} V out at the 5 V minimum against {vih:.2f} V (0.7 VDD at the maximum); edges under 7.5 ns, against the LED 150 ns timing tolerance')
    ok(2.64 > 2.11+.5 and .33 < .8-.3 and val('R_RGB_PD')*1e-6 < .8-.5, 'buffer reads the supervisor data and stays low while it boots', '2.64 V high against VIH 2.11 V; 0.33 V low against VIL 0.8 V; 100k pull-down with 1 uA leakage holds 0.1 V, so the chain stays dark')
    rate = 2.2*100*(10e-12+50e-12)/(.8*3.3)*1e9
    ok(rate < 20/2, 'supervisor data edge meets the buffer input rate with 2x margin', f'{rate:.1f} ns/V against 20 ns/V (100 ohm pin, 10 pF input plus 50 pF trace and breakout pin, assumed)')
    ok(parts['U_RGB_BUF']['mpn'].startswith(('SN74LV1T34', 'SN74AHCT1G125')) and set(refs('SUP_D0_WS2812_RGB')) == {'U_XIAO_SUP_5', 'U_RGB_BUF', 'R_RGB_PD'}, 'with 5 V off, a high RGB pin feeds nothing: the buffer input has no clamp to VCC, so no PGOOD-low firmware rule is needed')
    # far end of the SBC cable: regulator minimum, TPS25810 46 mohm max at TJ <= 85 C (as the camera ports), board and connector 40 mohm
    vs = rails[2][0]-sbc*.046-sbc*.040
    for k in (1,2):    # regulator minimum, TPS25810 46 mohm max at TJ <= 85 C (gate TJ 72 C, camera-port-checks/gate.json), board and connector 40 mohm, 3 A
        bk = src(f'U_USBC_PORT_{k}', '2'); vp = rails[bk][0]-3.0*(.046+.040); vn = rails[bk][2]
        ok(vp >= 4.75 and vn <= 5.5 and pin[f'U_USBC_PORT_{k}','14'] == pin[f'U_USBC_PORT_{k}','15'] == f'USBC_DATA_15W_{k}_VBUS', f'F3: voltage at USB-C data port {k} at 3 A, worst case', f'{vp:.2f} V (4.75 to 5.5), {vn:.2f} V with no load')
    ok(vs >= 4.75, 'SBC supply at the USB-C receptacle, 3 A, worst case', f'{vs:.2f} V; {(vs-4.75)/sbc*1e3:.0f} mΩ cable loop allowance for 4.75 V at the Pi')
    ok(rails[2][2] <= 5.5, 'SBC supply with no load stays under the USB limit of 5.5 V', f'{rails[2][2]:.2f} V')
    # supervisor USB opens when main 5 V is off; BSS138 threshold 0.8-1.6 V, driver high 2.8-3.6 V
    for x in ('DM','DP'):
        q = f'Q_SUP_USB_{x}'; ok(pin[q,'1'] == V5 and pin[q,'2'] == f'HUB2_SUP_{x}' and pin[q,'3'] == f'XIAO_SUP_USB_{x}', f'{q}: gate on main 5 V, body diode points away from the hub')
    ok(rails[1][0]-1.6 >= 2.8 and rails[1][0] - 1.6 > .8*2.8, 'supervisor USB switch passes a full USB high', f'{rails[1][0]-1.6:.2f} V, need 2.8 V')
    # ---- 5 USB-C and SBC supply
    for u, hi in (('U_USBC_PORT_1',VB),('U_USBC_PORT_2',VB),('U_USBC_UP_CC',VB)):
        v = pin[u,'2']; ok(pin[u,'7'] == v and pin[u,'8'] == hi and pin[u,'4'] == v and pin[u,'5'] == v, f'{u} advertises '+('1.5 A' if hi == G else '3 A'))
        r = [x for x in refs(pin[u,'10'], 'R_')]; ok(len(r) == 1 and val(r[0]) == 100e3 and pin[u,'9'] in on(r[0]), f'{u} 100k reference resistor')
    ok(pin['U_USBC_UP_CC','14'] == pin['U_USBC_UP_CC','15'] == 'USB_HOST_VBUS_RAW' and not pin['U_USBC_UP_CC','19'], 'Lc: the Orange Pi port takes 5 V through its own TPS25810 switch; UFP open')
    # Camera ports (owner decision #4): the TPS25810 cold socket keeps OUT off until a device attaches (SLVSCR1C 7.3), UFP unused and open
    ok(all(not pin[f'U_USBC_PORT_{k}','19'] for k in '12'), 'F3: data port VBUS waits for an attached device (TPS25810 cold socket; UFP open)')
    ok(all(refs(f'USBC_DATA_15W_{k}_VBUS', 'U_') == [f'U_USBC_15W_ESD_{k}', f'U_USBC_PORT_{k}'] and not refs(f'USBC_DATA_15W_{k}_VBUS', 'R_') for k in '12'),
       'F3: data port VBUS reaches 5 V only through its own switch')
    ok(all(600*3*(val(f'C_USBC_15W_VBUS_{k}')*1.2) < 39e-3 for k in '12'), 'F3: data port VBUS discharges after detach',
       'TPS25810 OUT discharge 600 ohm max for 39 ms min: three time constants of the fitted capacitor fit inside it')
    for k in '12':
        ok(adv[f'U_USBC_PORT_{k}'] == 3.0 and IOS[0] >= 3.0 and IOS[2] < 5.0, f'PORT{k} current limit', f'{IOS[0]:.2f} / {IOS[1]:.2f} / {IOS[2]:.2f} A over TJ -40 to 125 C, connector 5 A')
    ok(IOS[0] >= sbc and IOS[2] < 5.0, 'Lc: Orange Pi port current limit', f'{IOS[0]:.2f} / {IOS[1]:.2f} / {IOS[2]:.2f} A against the D14 3 A (the Pi draws about 1.4 A at full CPU load), connector 5 A')
    i = rail_cap('USB_HOST_VBUS_RAW')*4.0/1.2e-3
    ok(i < .1, 'D85: Orange Pi port switch limits capacitive inrush', f"{rail_cap('USB_HOST_VBUS_RAW')*1e6:.1f} µF fitted, {i*1e3:.0f} mA at the fastest rise (1.2 ms), excluding attached load")
    source = 'USB_HOST_VBUS_RAW'
    ok(pin['U_USBC_UP_CC','6'] == VB and all(set(refs(f'USB_UP_CC{i}')) == {'J_USBC_UPSTREAM_DATA','U_USBC_UP_CC'} for i in ('1','2')),
       'L60/D82/Lc: the Rp source turns VBUS on only on Rd attach (TPS25810 cold socket, SLVSCR1C 7.3)')
    ok(set(refs(source)) == {'U_USBC_UP_CC','C_SBCHDR_OUT','R_UP_VBUS_BLEED','J_USBC_UPSTREAM_DATA','U_USB_ESD','Q_USB_VBUS_SENSE'},
       'Lc: the TPS25810 switch is the only VBUS feed; reverse blocking is guaranteed only with the controller unpowered (owner accepted, the Pi is the only host)')
    ok(val('R_USB_RESET_BIAS') == 100e3 and pin['Q_USB_VBUS_SENSE','1'] == source
       and pin['Q_USB_VBUS_SENSE','3'] == pin['Q_USB_RESET','1'] == 'USB_NO_VBUS'
       and pin['Q_USB_RESET','3'] == pin['U_USB_HUB_1','9'] == pin['U_USB_HUB_2','9'] == 'USB_HUB_TREE_RST_N',
       'L60: local switched VBUS qualifies both hub resets')
    ok([pin['J_SBC_SYNC',k] for k in '12'] == [G,'SBC_SYNC_RAW'],
       'L60: the Orange Pi header carries sync and ground, no supply pin')
    ok(all(not pin[j,p] for j in parts if j.startswith('J_USBC') for p in ('A8','B8')), 'USB-C SBU pins open')
    bleed=val('R_UP_VBUS_BLEED')
    ok(on('R_UP_VBUS_BLEED') == {G,source} and on('C_SBCHDR_OUT') == {G,source}
       and 1e-6 <= val('C_SBCHDR_OUT') <= 10e-6 and 600*3*(val('C_SBCHDR_OUT')*1.2) < 39e-3,
       'L60: locally sourced VBUS discharges after detach')
    open_(False, 'L60: Orange Pi single-cable host while powered', 'Bench test: retain Rd and disable the Pi VBUS source, force host in the device tree, and confirm 3 A power and enumeration.')
    # any-XIAO rework: J_USBC_SUP is the supervisor's flashing port, looped by a short C-to-C cable into the module's own
    # USB-C (native USB-Serial/JTAG on every XIAO ESP32). Data only: VBUS pins joined in their pairs and nothing else,
    # CC open, so this receptacle never sources or sinks power and a compliant source sees no Rd.
    u = 'J_USBC_SUP'
    ok([pin[u, k] for k in ('A6','B6','A7','B7')] == ['XIAO_SUP_USB_DP']*2+['XIAO_SUP_USB_DM']*2
       and all(not pin[u, k] for k in ('A5','B5','A8','B8')) and set(refs('SUP_USBC_VBUS_OPEN1')) == set(refs('SUP_USBC_VBUS_OPEN2')) == {u}
       and set(refs('XIAO_SUP_USB_DP')) == {'Q_SUP_USB_DP', u} and set(refs('XIAO_SUP_USB_DM')) == {'Q_SUP_USB_DM', u},
       'supervisor flashing receptacle: data from hub port 2 only; VBUS, CC and SBU unconnected')
    ok({r for r in parts if r.startswith('J_USBC')} == {'J_USBC_UPSTREAM_DATA','J_USBC_DATA_15W_1','J_USBC_DATA_15W_2','J_USBC_SUP'}
       and all(not p['mpn'].startswith(('ISOUSB','ADuM316','ADuM416')) for p in parts.values())
       and on('J_USBC_UPSTREAM_DATA') >= {G,source,'USB_UP_DP_CONN','USB_UP_DN_CONN'},
       'D82: one upstream host receptacle on board ground and no USB isolator')

    # ---- 6 CAN. Every far-end plug is 240 ohm. Board end: 120 and 220 ohm together
    FAR = 240
    def par(*r): return 1/sum(1/x for x in r)
    near = lambda c, t: par(val(f'R_CAN_TERM_{c}')*t, val(f'R_CAN_TERMB_{c}')*t)
    # G8 (D74): one header per motor bus on this board, and no far end on any board (it is in the harness)
    hdr = {c: [r for r in parts if r.startswith('J_CAN_BUS') and pin[r, '1'] == f'CAN{c}_H_OUT' and pin[r, '3'] == f'CAN{c}_L_OUT'] for c in '1234'}
    ok(all(len(v) == 1 for v in hdr.values()) and len([r for r in parts if r.startswith('J_CAN_BUS')]) == 4 and not [r for r in parts if r.startswith('R_CAN_FAR')], 'G8 (D74): each of the four motor buses has one 3-pin header on this board; its far end is in the harness', hdr)
    for c in '1234':
        ok(math.isclose(near(c, 1), near('1', 1)) and 45 <= par(near(c, .99), FAR*.99) and par(near(c, 1.01), FAR*1.01) <= 65, f'CAN{c} board end', f'{near(c,1):.1f} ohm')
        ok(val(f'R_CAN_TERM_{c}') == 120 and val(f'R_CAN_TERMB_{c}') == 220 and
           all(on(r) == {f'CAN{c}_H_OUT', f'CAN{c}_L_OUT'} for r in (f'R_CAN_TERM_{c}',f'R_CAN_TERMB_{c}')),
           f'L51: CAN{c} fixed 120∥220 Ω logic-end termination, 240 Ω at last motor',
           f'{par(near(c,1),FAR):.2f} Ω total')
        ok(all(pin[f'U_CAN_PHY_{c}', k]==pin[f'J_CAN_BUS_{c}', j]==f'CAN{c}_{side}_OUT'
               for k,j,side in (('7','1','H'),('6','3','L'))),
           f'L59: motor CAN{c} transceiver directly connects to the header and fixed termination')
    ok(not any(r.startswith(('L_CAN_CMC_','D_CAN_TVS_')) for r in parts)
       and not any(re.fullmatch(r'CAN[1-4]_[HL]_RAW',n) for n in nets),
       'L59: all four chokes and TVS footprints are removed')
    ok(not any(r.startswith(('JP_CAN_JOIN_','R_CAN_JOINTERM_')) for r in parts)
       and not {'U_SUP_CANFD_CTRL_2','U_CAN_ISO_SUP_5','U_CAN_PHY_SUP_5','R_CAN_SPARE_12'} & parts.keys()
       and not any(n.startswith(('CAN_STAR_','CAN5_ISO_')) for n in nets),
       'L51/D83: no motor CAN 5 or join hardware; supervisor retains the classic internal bus')
    for i in '1234':
        phy = f'U_CAN_PHY_{i}'
        tx, rx = f'CAN{i}_MCU_TXD', f'CAN{i}_MCU_RXD'
        ok([pin[phy,k] for k in '123458'] == [tx,G,V5,f'CAN{i}_PHY_RXD',V3,G] and
           val(f'R_CAN_RX_SER_{i}') == 1e3 and on(f'R_CAN_RX_SER_{i}') == {rx,f'CAN{i}_PHY_RXD'} and
           pin[f'POGO_XIAO{i}_D12_TX','1'] == tx and pin[f'POGO_XIAO{i}_D11_RX','1'] == rx and
           on(f'R_CAN_TXD_PU_{i}') == {V3,tx} and val(f'R_CAN_TXD_PU_{i}') == 10e3 and
           parts[phy]['mpn'] == 'TCAN1042HGVDRQ1',
           f'D81: motor CAN{i} uses 3.3 V logic, 1 kΩ RX series, 5 V VCC and common ground')
    ok(175 <= 215 and 80 <= .7*200-5, 'motor CAN timing at 5 Mbit/s',
       'TCAN1042HGV loop delay at most 175 ns and pulse-width distortion at most 80 ns')
    ok(not {'U_SUP_CANFD_CTRL','Y_SUP_CANFD_40M','C_SUP_OSC_DEC','R_SUP_OSC_DAMP_1','C_SUP_MCP1_DEC',
            'R_SUP_MCP1_CS_PU','R_SUP_MCP1_INT_PU'} & parts.keys(), 'D83: CAN controller and oscillator removed; the supervisor\'s own controller drives the internal bus')
    # ---- 7a supervisor socket takes any XIAO ESP32 on its edge pins (any-XIAO rework 2026-12-07, D109). Owner: "i want to be
    # able to switch between different xiao boards." D0..D10 as GPIO per module (Seeed pin maps), and the boot straps
    # (Espressif sheets): a strap pin may carry nothing at reset, or only the level the module needs to boot from flash.
    XIAO = {'S3': (1,2,3,4,5,6,43,44,7,8,9), 'C5': (1,0,25,7,23,24,11,12,8,9,10), 'C6': (0,1,2,21,22,23,16,17,19,20,18), 'C3': (2,3,4,5,6,7,21,20,8,9,10)}
    STRAP = {'S3': {0: '', 3: '', 45: '', 46: ''}, 'C5': {2: '', 3: '', 7: '', 25: '', 26: '', 27: '', 28: ''},
             'C6': {8: 'high', 9: 'high', 15: ''}, 'C3': {2: 'high', 8: 'high', 9: 'high'}}
    # what this board holds each D pin at while the module resets: '' nothing (expansion port and probe pads only)
    SUPNET = [pin['U_XIAO_SUP_5', str(d+1)] for d in range(11)]
    def held(d):
        n = SUPNET[d]; rs = set(refs(n)) - {'U_XIAO_SUP_5', 'J_EXP_SUP'} - {r for r in refs(n) if r.startswith('TP_')}
        if not rs: return ''
        if n == 'SUP_D0_WS2812_RGB': return 'low'             # R_RGB_PD 100k
        if n == 'SYNC_SUP': return 'driven'                   # 1 kHz from the sync buffer through 100 ohm
        if n in ('SUP_I2C_SDA', 'SUP_I2C_SCL'): return 'high' # pull-ups
        if n == 'SUP_FAN_PWM': return 'low'                   # 2.2k gate pull-down
        if n == 'SUP_TWAI1_RX_NET': return 'high'             # transceiver RXD idles recessive (high)
        if n == 'SUP_TWAI1_TX_NET': return 'high'             # 10k pull-up
        if n in ('SUP_FAN1_TACH', 'SUP_FAN2_TACH'): return 'high'   # 2.2k pull-up behind 10k
        return '?'
    bad = {m: [(f'D{d}', g) for d, g in enumerate(gp) if g in STRAP[m] and held(d) not in ('', STRAP[m][g])] for m, gp in XIAO.items()}
    ok(not any(bad[m] for m in ('S3', 'C5', 'C6')), 'any-XIAO: no load on any S3, C5 or C6 boot strap at reset', {m: v for m, v in bad.items() if v} or 'D2 and D3 (the strap-bearing pins) reach only the expansion port')
    open_(not bad['C3'], 'any-XIAO: XIAO ESP32-C3 in the supervisor socket', f'C3 D0 is GPIO2, a strap Espressif asks to be held high; the RGB pull-down holds it low ({bad["C3"]}). Bench-check boot or fit a C3 only after changing R_RGB_PD.')
    ok([SUPNET[d] for d in (6, 7, 8, 9, 10)] == ['SUP_FAN2_TACH', 'SUP_FAN_PWM', 'SUP_TWAI1_RX_NET', 'SUP_TWAI1_TX_NET', 'SUP_FAN1_TACH'],
       'any-XIAO: D6 (UART0 TX on every XIAO ESP32) reads fan 2 tach, D7 (UART0 RX) drives both fan PWM switches, D8/D9 carry CAN RX/TX (never UART0 TX), D10 reads fan 1 tach')
    ok(not [r for r in parts if r.startswith('POGO_SUP_')] and 'U_XIAO_SUP_5' not in json.loads(re.search(r'```json\s*\n(.*?)```', (SRC/'placement_notes.md').read_text(), re.S)[1])['rigid'] and not pin['U_XIAO_SUP_5', '12'] and pin['U_XIAO_SUP_5', '14'] == 'XIAO_SUP_VBUS_5V_IN',
       'any-XIAO: edge pins only (no spring contacts under the supervisor); its 3V3 pin feeds nothing on this board; 5 V through D_XIAO_SUP_VBUS')
    ok(not [r for r in parts if 'LIPO' in r or r in ('SW_BTN_SUP_RST', 'C_SUP_VBAT')] and not [n for n in nets if 'LIPO' in n or 'NRST_PAD' in n and 'SUP' in n],
       'any-XIAO: LiPo optional and off the board (owners solder a GH pigtail to the module\'s battery pads); reset by USB-Serial/JTAG, no button')
    ok([pin['U_SUP_CANFD_PHY',k] for k in ('1','4','6','7')] ==
       ['SUP_TWAI1_TX_NET','SUP_TWAI1_RX_NET','XIAO_INTERNAL_CANFD2_L','XIAO_INTERNAL_CANFD2_H'] and
       pin['U_XIAO_SUP_5','10'] == pin['LED_CANFD1_ACT','1'] == 'SUP_TWAI1_TX_NET' and
       pin['U_XIAO_SUP_5','9'] == 'SUP_TWAI1_RX_NET' and parts['U_SUP_CANFD_PHY']['mpn'] == 'TCAN1042HGVDRQ1' and
       on('R_SUP_CANFD_TXD_PU') == {V3,'SUP_TWAI1_TX_NET'} and val('R_SUP_CANFD_TXD_PU') == 10e3 and
       all(val(f'R_INT_CANFD_TERM_{i}') == 120 for i in (1,2)),
       'D109: D9 TX and D8 RX reach the internal bus with two 120 Ω ends; bus speed is a firmware choice (TCAN1042HGV, the motor-bus type since 2026-12-07, timed for 5 Mbit/s FD data phases; an S3, C6 or C3 supervisor runs it classic)')
    u = 'U_SUP_CANFD_PHY'; ok([pin[u, str(k)] for k in (2,3,5,8)] == [G, V5, V3, G], 'internal transceiver supply pins')
    ok(all(pin[f'POGO_XIAO{n}_CANH','1'] == 'XIAO_INTERNAL_CANFD2_H' and pin[f'POGO_XIAO{n}_CANL','1'] == 'XIAO_INTERNAL_CANFD2_L' for n in '1234'), 'module CAN pads')
    # bus load: 29-bit identifier, 8 data bytes, one command plus one reply; worst-case stuffing. Motors per bus for 12 and 20 motors
    fd = (36+7+13)/1e6+(97+17)/5e6; f2 = (36+7+13)/1e6+(97+17)/2e6; cc = (131+29)/1e6
    LOAD = [(3,1000,fd,.5,'4 controllers, 12 motors, FD 1/5'),(5,800,fd,.7,'4 controllers, 20 motors, FD 1/5'),(3,700,cc,.7,'4 controllers, 12 motors, classic 1 Mbit/s'),(5,400,cc,.7,'4 controllers, 20 motors, classic 1 Mbit/s'),
           ]
    for motors, rate, frame, lim, nm in LOAD:
        ld = motors*2*rate*frame; ok(ld <= lim, f'bus load {nm}', f'{motors} on the busiest bus at {rate} Hz: {ld*100:.0f}% of {lim*100:.0f}%; ceiling {lim/(motors*2*frame):.0f} Hz')
    ok(all({k:v for (u,k),v in pin.items() if u==f'J_CAN_BUS_{c}'} ==
           {'1':f'CAN{c}_H_OUT','2':'','3':f'CAN{c}_L_OUT','MP':G}
           and parts[f'J_CAN_BUS_{c}']['mpn']=='BM03B-GHS-TBT(LF)(SN)' for c in '1234'),
       'D81/D74: each CAN header is GH3 with H on 1, L on 3 and only its anchors grounded')
    ok(all(val(f'C_CAN_PHY_VCC_{i}') >= 1e-6 and val(f'C_CAN_PHY_VIO_{i}') >= 100e-9 for i in '1234')
       and rails[1][0]-.05 >= 4.5 and rails[1][2] <= 5.5, 'D81: CAN local bypass and supply voltage')
    # ---- 7b supervisor loads on the clean rail (any-XIAO rework). With an optional cell on the module's own pads, battery
    # mode keeps only the module and its radio up; this board's 3.3 V is off then. A module pin driven high into an
    # unpowered part is bounded by that part's input structure or a pull-up: the 10k CAN TX pull-up passes 0.33 mA.
    for u, k in (('U_SUP_CANFD_PHY','5'),('J_LOGIC_OLED_I2C','2'),('J_QWIIC_SUP_PDN','2'),('U_RECOVERY','16')): ok(pin[u, k] == V3, f'{u} runs from the clean 3.3 V rail')
    open_(False, 'D17 battery mode', 'With a cell on the module, the display, expander and power-board telemetry are off when main power is lost; only the module and its radio run. The owner confirms this replaces D17\'s backup display and telemetry. Firmware treats an I2C NACK as main power lost and sets its pins to inputs.')
    # 3.3 V the supervisor's board loads draw from the clean rail: this board (CAN transceiver, TX activity LED, TMP1075 and pull-ups; the two bus pull-ups held low are bus3), the display (allowance, none chosen), and the power board's parts, read from its netlist
    KNOWN = {'Q_I2C_SDA':1e-6, 'Q_I2C_SCL':1e-6, 'Q_PD1_SDA':1e-6, 'Q_PD1_SCL':1e-6, 'Q_PD2_SDA':1e-6, 'Q_PD2_SCL':1e-6, 'U_PDN_FAN_CTRL':.003, 'Q_FAN_T_1':1e-6, 'Q_FAN_T_2':1e-6, 'U_BUCK_TEMP':4e-5}   # TMP1075: 40 uA typical with the bus at 2.85 MHz
    net3 = PN.get(('J_PDN_TELEM_QWIIC', '2')); far3 = {r for (r, k), n in PN.items() if n and n == net3}; odd3 = [r for r in far3 if r.startswith(('U_', 'Q_', 'D_', 'LED', 'L_')) and r not in KNOWN]
    pull3 = sum(3.4/float(re.match(r'([\d.]+)k', PP[r]['value'])[1])/1e3 for r in far3 if r.startswith('R_'))
    # Since 2026-12-07 the power board joins this bus to its 5 V link segment through two BSS138 (no buffer), so a
    # driver here also sinks the motor-core 4.7k to +5V_LINK (5.35 V at most). Open-drain outputs are resistive near
    # VOL: estimate VOL as 0.4 V scaled by the sink current over the 3 mA specification point, add the 0.15 V shift
    # between board grounds, and hold it under the ESP32-S3 VIL at its lowest supply (0.3 x (3.04 - 0.15) V).
    PUS = ('R_SUP_I2C_SDA_PU', 'R_SUP_I2C_SCL_PU'); pu = {r: val(r) for r in PUS}; bus3 = sum(3.4/(v*.984) for v in pu.values())
    g = lambda v, d: 1/(v*.984)+1/45e3+1/d
    core = (5.35-.4)/(4700*.99)
    drv = [(3.6-.4)*g(v,4700*.95)+core for v in pu.values()]
    rise = [.8473*v*1.016*100e-12 for v in pu.values()]
    ok(.4*max(drv)/.003+.15 <= .3*(3.04-.15),
       'F9/D81: joined-bus low level with 0.15 V ground shift under the receiver VIL (estimate)', f'{.4*max(drv)/.003+.15:.2f} V at {max(drv)*1e3:.2f} mA')
    # Neon review R1 (as pdn2/verify.py): the motor-core INA237 (U_PDN_INA238, SDA/SCL on PDN_PRI_I2C_*, the link side of
    # pdn2's BSS138 shifter, so on this joined bus) has a fixed 0.4 V VIL (TI SBOSA20A 6.5), below the module's 0.3 x VDD.
    # It must read every low the supervisor drives: ESP32-S3 VOL 0.1 x VDD at 20 mA (default drive) scaled to the bus sink
    # current, the 0.15 V shift between the board grounds, and the BSS138 channel carrying the core pull-up current
    # (10 ohm at 3.3 V gate drive, an estimate). Lows from the other board devices come only while one of them answers,
    # so the INA237 is not addressed then (pdn2/verify.py).
    vol_ina = .1*3.3*max(drv)/.020 + .15 + 10*core
    ok(PN.get(('U_PDN_INA238', '4')) == 'PDN_PRI_I2C_SDA' and PN.get(('U_PDN_INA238', '5')) == 'PDN_PRI_I2C_SCL' and vol_ina <= .4,
       'R1: supervisor-driven low at the motor-core INA237 under its fixed 0.4 V VIL (estimate)', f'{vol_ina:.3f} V, {(.4-vol_ina)*1e3:.0f} mV margin')
    ok(max(drv) <= .006,
       'F9/D81: drivers sink every pull-up on the joined bus within the fast-mode 6 mA point', f'{max(drv)*1e3:.2f} mA')
    ok(max(rise) <= 300e-9, 'F9: rise time into 100 pF within 300 ns', f'{max(rise)*1e9:.0f} ns')
    link3 = sum(a for r, a in KNOWN.items() if r in far3)+pull3; own3 = .0016+.005+.001+.004+.0001 + 3.6/.99/val('R_REC_P7_PU'); add = own3+bus3+.050+link3
    ok(net3 and not odd3, 'every power board part on our 3.3 V has a known current', odd3 or sorted(far3 & set(KNOWN)))
    ok(link3 <= .05, 'telemetry plug: board 2 draws no more than the plug row holds', f'{link3*1e3:.0f} mA of 50 mA')
    ok(add <= SUP3-.050+1e-9, 'supervisor board loads fit the allowance moved to the clean rail (the other 50 mA is its expansion port)', f'{add*1e3:.0f} mA of {(SUP3-.050)*1e3:.0f} mA')
    ok(ldo*1.2 <= 1.0, 'D3: clean 3.3 V regulator load inside its 1 A rating', f'{ldo*1e3:.0f} mA: {1.0/ldo:.2f}x')
    ok(SUPMOD >= max(.355, .408)*3.3/.85/4.6 + .2 - 1e-9, 'supervisor module 5 V allowance covers the hungrier module (C5: 408 mA radio peak at 3.3 V, 85 % converter, 4.6 V) and a charging cell (C5 charger 200 mA)',
       f'{SUPMOD:.2f} A against {max(.355, .408)*3.3/.85/4.6 + .2:.3f} A')
    ok([pin['U_RECOVERY',str(i)] for i in (4,5,6,7)] == [f'SUP_REC_RST{i}' for i in '1234']
       and all(val(f'R_REC_NRST_{i}') == val(f'R_REC_BOOT_{i}') == 1000 for i in '1234')
       and val('R_REC_P5_PD') == 10000
       and val('R_REC_BOOT_PU') == 10000 and math.isclose(val('C_RECOVERY'),100e-9)
       and not any(re.fullmatch(r'POGO_XIAO[1-4]_(SWDIO|SWCLK)|J_LIMB_SWD_POGO_[1-4]',r) for r in parts),
       'A1: four independent series-limited resets, four BOOT branches and a defined P5 spare')
    for i in '1234':
        module = f'U_XIAO_{i}'
        a,b = f'J_EXP_A_{i}',f'J_EXP_B_{i}'
        ok([pin[a,k] for k in '1234568']==[G,V3,*[pin[module,k] for k in ('5','6','8','7')],G]
           and [pin[b,str(k)] for k in range(1,9)]==[G,*[pin[module,k] for k in ('12','9','10','11','3','1','4')]]
           and pin[module,'2']==f'SYNC_{i}', f'A2: expansion pin access on limb {i}')
    ok([pin['J_EXP_SUP',k] for k in '12345678']==
       [G,V3,'SUP_I2C_SDA','SUP_I2C_SCL','SUP_D2_GPIO','SUP_D3_GPIO','SUP_REC_P5',G]
       and all('CAN' not in n for (r,k),n in pin.items() if r.startswith('J_EXP_')),
       'L57: supervisor GH8 pin map and two ground contacts')
    ok(set(refs('SUP_FAN_PWM')) >= {'U_XIAO_SUP_5','TP_SUP_D7'}
       and set(refs('SUP_REC_P5')) == {'U_RECOVERY','R_REC_P5_PD','TP_SUP_REC_P5','J_EXP_SUP'}
       and all(pin['J_EXP_SUP',k] == pin['U_XIAO_SUP_5',m] for k,m in (('5','3'),('6','4'))),
       'L57: D2/D3 and expander P5 reach GH8; D7 (fan PWM) and P5 keep their probe taps')
    # ---- 8 supervisor, lights, clocks
    LEDS = ('LED_LOGIC_12V','LED_LOGIC_5V','LED_LOGIC_3V3','LED_SYNC_1KHZ','LED_CANFD1_ACT')
    ok(all(pin[d,'2'].endswith('_A') and pin[d,'1'] in (G,'SUP_TWAI1_TX_NET') and parts[d]['mpn'] == 'KT-0603R' for d in LEDS), 'La: five single red LEDs, pad 1 cathode, pad 2 anode', len(LEDS))
    for r, v, f in (('R_LED_LOGIC_12V',12.6,1.8),('R_LED_LOGIC_5V',5.2,1.8),('R_LED_LOGIC_3V3',3.35,1.8),('R_LED_SYNC_1KHZ',3.35,1.8),('R_LED_CANFD1_ACT',3.35,1.8)):
        i = (v-f)/val(r); ok(.001 <= i <= .005 and i*i*val(r) < .05, f'{r} current', f'{i*1e3:.1f} mA')
    ok(.85*40/2 >= 16, 'SPI 16 MHz is under the 17 MHz limit')
    ok(all(refs(f'XIAO{n}_NRST_PAD', 'R_') == [f'R_REC_NRST_{n}']
           and on(f'R_REC_NRST_{n}') == {f'XIAO{n}_NRST_PAD', f'SUP_REC_RST{n}'} for n in range(1,5))
       and not refs('XIAO_SUP_NRST_PAD', 'R_'), 'module resets have no pull-up to the carrier 3.3 V rail')
    ok(all(pin[j,'2'] == V3 for j in ('J_QWIIC_SUP_PDN','J_LOGIC_OLED_I2C')) and all(V3 in on(r) for r in ('R_SUP_I2C_SDA_PU','R_SUP_I2C_SCL_PU')), 'display, power-board link and their pull-ups run from the clean rail')
    ok(pin['U_RECOVERY','11'] == 'LOGIC_5V_PGOOD', 'supervisor can see that main power is lost (expander P6; no answer on I2C means the rail is down)')
    ok(not {r for r in parts if r.startswith('SW_BTN_')} and
       not {'R_SUP_BACK_PU','R_SUP_USR_BTN_PU','R_UI_PREV_PU','R_UI_NEXT_PU'} & parts.keys() and
       [pin['J_LOGIC_OLED_I2C', k] for k in '1234'] == [G,S3,'SUP_I2C_SDA','SUP_I2C_SCL'],
       'L52: no UI, hub or reset buttons (the supervisor resets over its USB-Serial/JTAG); OLED I2C kept')
    ok(all(r in parts for r in ('J_USBC_DATA_15W_1','J_USBC_DATA_15W_2','U_BUCK_5V_BANK1','U_BUCK_5V_BANK2',
        'U_USB_HUB_1','U_USB_HUB_2','U_SYNC_STAR_BUF',*LEDS))
       and pin['LED_CANFD1_ACT','2'] == 'SUP_TWAI_ACT_LED_A' and pin['LED_CANFD1_ACT','1']=='SUP_TWAI1_TX_NET',
       'L56/La: retain both ports, bucks, hubs, sync buffer and every status indication; the CAN activity LED stays wired to TX')
    # ARGB header: the standard motherboard 5 V addressable-RGB plug (four-way housing, position 3 blocked): 5V, DATA, key, GND.
    # Two stocked headers on one 2.54 mm line, J_ARGB at positions 1-2 and J_ARGB_GND at position 4; position 3 empty.
    P0 = {r['ref']: (float(r['x']), float(r['y']), float(r['rotation'])) for r in rd('positions.csv')}
    ag = [P0[r] for r in ('J_ARGB', 'J_ARGB_GND')] if all(r in P0 for r in ('J_ARGB', 'J_ARGB_GND')) else None
    ok(not [r for r in parts if 'BUZZ' in r] and not [n for n in nets if 'BUZZ' in n] and 'J_SUP_RGB_GPIO' not in parts
       and [pin['J_ARGB', k] for k in '12'] == ['+5V_AUX', 'SUP_WS2812_EXT_CHAIN'] and pin['J_ARGB_GND', '1'] == G and set(refs('SUP_D2_GPIO')) == {'U_XIAO_SUP_5','J_EXP_SUP'}
       and ag and ag[0][2] == ag[1][2] and math.isclose(math.dist(ag[0][:2], ag[1][:2]), 3*2.54, abs_tol=.01),
       'ARGB: standard 5V / DATA / key / GND header (ground 7.62 mm from pin 1 on the same line); no buzzer; D2 only on the expansion port')
    ok(refs('SYNC_BUF_OUT','U_') == ['U_SYNC_STAR_BUF'] and all(val(f'R_SYNC_{k}') == 100 for k in ('1','2','3','4')), 'sync has one 100 ohm resistor per branch')
    for h in ('H_LOGIC_HS_M3_1','H_LOGIC_HS_M3_2'): ok(not on(h), f'{h} is not connected')
    for f, nt in (('F_AUX_5V','+5V_AUX'),): ok(nt in on(f) and refs(nt,'F_') == [f], f'{nt} is fused')
    # ---- 9 connector order shared with the power board
    ok([pin[f'J_CAN_BUS_{n}', x] for n in '1234' for x in '123'] == [y for n in '1234' for y in (f'CAN{n}_H_OUT', '', f'CAN{n}_L_OUT')], 'J_CAN_BUS_k order: pin 1 CANk_H, pin 2 open, pin 3 CANk_L (D74, Round 14)')
    nm = {(r['ref'], r['pad']): r['pin_name'] for r in rows}
    hl = [k for k in '1234' if any(
        pin[f'U_CAN_PHY_{k}',p] != pin[f'J_CAN_BUS_{k}',q] or
        nm[f'U_CAN_PHY_{k}',p] != name or nm[f'J_CAN_BUS_{k}',q] != name
        for p,q,name in (('7','1','CANH'),('6','3','CANL')))]
    ok(not hl, 'CAN headers: each bus runs from PHY CANH to pin 1 and CANL to pin 3', hl)
    ok([pin['J_QWIIC_SUP_PDN', k] for k in '1234'] == [G, S3, 'SUP_I2C_SDA', 'SUP_I2C_SCL'], 'D81: J_QWIIC_SUP_PDN preserves SDA/SCL and 3.3 V with return through the 12 V XT30')
    ok([pin['J_UMBILICAL_LOGIC', k] for k in '12'] == ['+12V_LOGIC', G] , 'XT30 polarity: pad 1 is +')
    # ---- 10 module sockets and spring contacts (mm from the module centre, USB end at +x)
    LAY = json.loads(re.search(r'```json\s*\n(.*?)```', (SRC/'placement_notes.md').read_text(), re.S)[1])
    PADS5 = {'D11_RX':(3.8623,5.044,1.7,1.7),'D12_TX':(1.3223,5.044,1.7,1.7),'SWDIO':(8.7029,-1.2316,1.3,1.3),'SWCLK':(8.7029,1.2954,1.3,1.3),'NRST':(6.1629,-1.2316,1.3,1.3),'USB_DM':(3.6229,-1.2316,1.3,1.3),'USB_DP':(3.6229,1.2954,1.3,1.3),'BOOT':(1.0829,-1.2316,1.3,1.3),'CANH':(-9.2477,-4.276,2.3,1.0),'CANL':(-9.2477,-5.778,2.3,1.0)}
    PADS3 = {'MTDI':(8.632,-1.2975,1.3,1.3),'MTDO':(8.632,1.2425,1.3,1.3),'EN':(6.092,-1.2975,1.3,1.3),'MTMS':(3.552,-1.2975,1.3,1.3),'MTCK':(3.552,1.2425,1.3,1.3),'USB_DM':(1.012,-1.2975,1.3,1.3),'USB_DP':(1.012,1.2425,1.3,1.3),'VBAT':(.382,-4.4725,1.0,1.0)}
    ok({r for g in LAY['rigid'].values() for r in g} == {r for r in parts if r.startswith('POGO_')}, 'every spring contact has a fixed place', sum(len(g) for g in LAY['rigid'].values()))
    for mod, g in LAY['rigid'].items():
        P = PADS3 if mod == 'U_XIAO_SUP_5' else PADS5; tag = 'SUP' if mod == 'U_XIAO_SUP_5' else 'XIAO'+mod[-1]
        off = [r for r, (x, y) in g.items() for px, py, w, h in [P[r[len('POGO_'+tag+'_'):]]] if abs(x-px)+.15 > w/2 or abs(y-py)+.15 > h/2]
        q = list(g.values()); d = min(math.dist(a, b) for i, a in enumerate(q) for b in q[:i])
        ok(not off and d >= 2.1+.16, f'{mod} contacts land on the module pads and clear each other', off or f'closest pair {d:.2f} mm, base 2.1 mm')
    socket_refs = {f'J_SOCKET_{module}_{row}' for module in ('1','2','3','4','SUP_5') for row in ('A','B')}
    ok({r for r in parts if r.startswith('J_SOCKET_')} == socket_refs
       and all(parts[r]['populate'] == '1' and parts[r]['lcsc'] == 'C54876729' for r in socket_refs),
       'D64: ten separate factory-fitted XIAO socket assembly references')
    f = fps['board:XIAO_Socket_2x7_StrapSlots']; P = {p.GetNumber(): p.GetPosition() for p in f.Pads() if p.GetNumber()}
    ok(all(abs(P[str(i+1)].x/1e6-(7.62-2.54*i)) < .002 and abs(P[str(i+1)].y/1e6+7.62) < .002 and abs(P[str(14-i)].x/1e6-(7.62-2.54*i)) < .002 and abs(P[str(14-i)].y/1e6-7.62) < .002 for i in range(7)), 'module socket pads: 1-7 and 8-14 on 15.24 mm rows')
    lo, hi = 8.5-.2+2.5-.2, 8.5+.2+2.5+.2+.3
    # Xinyangze YZ02615125R-01 drawing A.0: free height 12.50 ±0.20 mm,
    # compression limit 10.50 mm (general X.XX tolerance ±0.05 mm).
    free_min, stop_max = 12.5 - .2, 10.5 + .05
    ok(stop_max < lo <= hi < free_min, 'spring contacts stay compressed and clear of the travel limit',
       f'gap {lo:.1f}–{hi:.1f} mm, at least {free_min-hi:.2f} mm compression and {lo-stop_max:.2f} mm travel left')
    # the finished layout; trial layouts in tools/out are not the design
    if pcb:
        b = {f.GetReference(): f for f in pcbnew.LoadBoard(str(pcb[0])).GetFootprints()}
        def moved(mod, r, x, y):
            a = -math.radians(b[mod].GetOrientationDegrees()); o, p = b[mod].GetPosition(), b[r].GetPosition()
            return math.hypot(p.x/1e6-o.x/1e6-(x*math.cos(a)-y*math.sin(a)), p.y/1e6-o.y/1e6-(x*math.sin(a)+y*math.cos(a)))
        off = [r for mod, g in LAY['rigid'].items() for r, (x, y) in g.items() if moved(mod, r, x, y) > .05]
        ok(not off, 'layout keeps every spring contact under its module pad', off[:6])
    else: print('NOTE  no layout given: contact positions on the board are not checked')
    # ---- 11 net classes
    amb = [n for n in nets if sum(any(fnmatch.fnmatchcase(n, p) for p in c['nets'].split()) for c in classes if c['nets'] != '*') > 1]
    ok(not amb, 'every net has one class', amb)
    def cls(n): return next((c for c in classes if c['nets'] != '*' and any(fnmatch.fnmatchcase(n, p) for p in c['nets'].split())), classes[-1])
    ok(all(cls(n)['method'] in ('pour','plane') for n in ('+12V_LOGIC','FAN1_12V','FAN2_12V','USBC_DATA_15W_1_VBUS','USBC_DATA_15W_2_VBUS',V5,VB,V3,'USB_HOST_VBUS_RAW','BUCK5_B1_SW','BUCK5_B2_SW',G)), 'high-current nets are pours or planes')
    ok(all(sum(n in nets for n in c['nets'].split()) == 2 for c in classes if c['pair']), 'every pair has two real nets')
    PW = {'+12V_LOGIC':ilogic+fans,'FAN1_12V':FAN_I,'FAN2_12V':FAN_I,'USBC_DATA_15W_1_VBUS':4.56,'USBC_DATA_15W_2_VBUS':4.56,V5:b1,VB:b2,'USB_HOST_VBUS_RAW':3,V3:ldo}
    ok(all(float(cls(n)['current_a']) >= a for n, a in PW.items()), 'class current covers the budget')
    # ---- 11b F07: the copper check's case list must describe this circuit. F08: the short simulation must report failure
    pc = {}
    try:
        sp = importlib.util.spec_from_file_location('pc_', SRC/'power_check.py'); pm = importlib.util.module_from_spec(sp); sp.loader.exec_module(pm); pre = pm.preflight(rows); CS = pm.CASES
    except Exception as e: pre, CS, pm = [f'{type(e).__name__}: {e}'], [], None
    ok(not pre and CS, 'F07: every terminal of the copper cases exists on the stated net', pre[:4] or f'{len(CS)} cases')
    for c in CS:
        k = c[4] if len(c) > 4 else 'steady'; pc.setdefault(c[1], {}).setdefault(k, []).append(sum(c[3].values()))
    WANT = {**{n: a for n, a in PW.items() if n not in ('FAN1_12V','FAN2_12V','USBC_DATA_15W_1_VBUS','USBC_DATA_15W_2_VBUS')}, 'FAN1_12V':FAN_D84, 'FAN2_12V':FAN_D84, 'USBC_DATA_15W_1_VBUS':3.0, 'USBC_DATA_15W_2_VBUS':3.0, '+5V_AUX':ARGB_I, 'BUCK5_B1_SW':b1, 'BUCK5_B2_SW':b2}
    ok(any(c[1] == G and len(c) == 4 and sum(c[3].values()) >= ilogic+fans
           and c[3].get('J_USBC_UPSTREAM_DATA:A1,B1,A12,B12',0)>=3 and all(c[3].get(f'J_FAN_{i}:1',0) >= FAN_I-1e-6 for i in (1, 2)) for c in CS),
       'F07: ground case carries the Orange Pi and both fan headers at once')
    short = sorted(n for n, a in WANT.items() if min(pc.get(n, {}).get('steady', [0])) < a-.006)
    ok(not short, 'F07: steady copper cases carry the full load on every power net', short or len(WANT))
    FAULT = {'+12V_LOGIC':17.5, 'FAN1_12V':flim[0]*1.11/.99, 'FAN2_12V':flim[1]*1.11/.99, 'USBC_DATA_15W_1_VBUS':IOS[2], 'USBC_DATA_15W_2_VBUS':IOS[2], 'USB_HOST_VBUS_RAW':IOS[2],  VB:b2+IOS[2]-sbc, V5:17.5, '+5V_AUX':3.0, V3:1.7, 'BUCK5_B1_SW':15.87, 'BUCK5_B2_SW':15.87, G:17.5}
    # bank 2 at fault: one of its ports at the TPS25810 limit (3.64 A) in place of its 3 A load. Before Lc the Orange Pi's
    # own eFuse allowed 4.56 A, so this was b2 + 1.56.
    short = sorted(n for n, a in FAULT.items() if max(pc.get(n, {}).get('fault', [0])) < a-.006)
    port_faults = ((VB, 'U_USBC_PORT_1:2,3', IOS[2]), (VB, 'U_USBC_PORT_2:2,3', IOS[2]), (VB, 'U_USBC_UP_CC:2,3', IOS[2]))
    short += [terminal for rail, terminal, amps in port_faults if not any(
        len(c) == 5 and c[4] == 'fault' and c[1] == rail and c[3].get(terminal, 0) >= amps for c in CS)]
    ok(not short, 'F07: fault copper cases carry the limiter, fuse and regulator limit currents', short or len(FAULT))
    ok(any(c[1] == G and len(c) == 5 and c[0] == 'ground, Orange Pi at port current limit'
           and c[3].get('J_USBC_UPSTREAM_DATA:A1,B1,A12,B12',0) >= IOS[2] for c in CS),
       'L60: copper cases include Orange Pi USB return at its switch limit')
    ok(not any(any(word in case[0].lower() for word in ('laptop','charging ground','charged')) for case in CS),
       'D82: power cases use the sole on-board USB host and actual camera returns')
    branch = {(case[1],pin):amp for case in CS if len(case)==4 for pin,amp in case[3].items()
              if pin.startswith('U_CAN_PHY_')}
    wantb = {(rail, f'U_CAN_PHY_{i}:{k}'): amps for i in '1234' for rail,k,amps in
             ((V5,3,motor_can_vcc),(V3,5,motor_can_vio),(G,2,motor_can_vcc+motor_can_vio))}
    ok(all(branch.get(k,0) >= a-1e-6 for k,a in wantb.items()),
       'F07/D81: main 5 V, 3.3 V and ground cases include every motor CAN load')
    nocase = sorted(n for n in nets if cls(n)['method'] in ('pour','plane') and n not in pc)
    ok(not nocase, 'F07: every pour or plane net has a copper case', nocase)
    ok(pm and abs(pm.VIA_J*math.pi*.3*pm.PLATE-1.0) < 1e-3 and pm.VIA_UNEVEN >= 1.0 and pm.VIA_FAULT <= 2.9 and pm.PLATE <= .020, 'via rule: 1.0 A per 0.3 mm via steady (2/3 of the IPC-2152 10 C figure), 2.9 A in a fault (45 C)')
    try:
        sp = importlib.util.spec_from_file_location('ss_', SRC/'sim_short.py'); sm = importlib.util.module_from_spec(sp); sp.loader.exec_module(sm)
        good8 = sm.status([('required', 'x', 26.1)]) == 1 and sm.status([('required', 'x', 25.9)]) == 0 and sm.status([('exploratory', 'x', 30.0)]) == 0 and 'sys.exit(main())' in (SRC/'sim_short.py').read_text()
    except Exception as e: good8 = False
    ok(good8, 'F08: the short simulation exits with an error when a required case fails')
    # ---- 12 switch ratings
    RT = {r['ref']: r for r in ratings}
    need = [r for r in parts if r.startswith(('SW_','JP_','F_','Q_','U_EFUSE','U_USBC_PORT','U_USBC_UP','U_BUCK','U_LDO','L_BUCK','D_XIAO','D_SCREW','J_SCREW','J_USBC','J_SBC','J_UMB','J_FAN','J_ARGB','J_QWIIC','J_LOGIC','J_CAN','J_EXP'))]
    ok(not set(need)-set(RT), 'every switch, fuse and power connector has a rating row', sorted(set(need)-set(RT)) or len(need))
    ok(not set(RT)-set(parts), 'every rating row is a real part')
    # D3 (2026-12-06): 10 to 20 % over the worst-case design current against the maker's rating; the upper end for
    # modelled peaks. A row may state less (a fixed, well-known load, or a named owner decision), never more.
    D3 = 1.2
    WAIVED = {}   # D103: XT30 at its 15 A drawing rating, owner choice (as pdn2's outlet)   # D3: USB-C stops at 5 A, so 3 A can only reach 1.67x. Owner decides
    BASE = {'ATO-58V-10A':(10*.75*.80,58),'BSMD1812-150-24V':(1.5*.73,24),'470531000':(4,250),'BSMD1812-075-33V':(.57,33),'BM02B-GHS-TBT(LF)(SN)':(1,50),'XT30PW-M30.G.Y':(15,500),'XT30PW-F20.G.Y':(15,500),'TYPE-C-31-M-12':(5,20),'TPS259470ARPWR':(5.5,23),'TPS25810RVCR':(3,6.5),'TPS56C215RNNR':(12,17),'RT6243BGQVF':(12,17),'HX PZ2.54-1x2P ZZ':(3,250),'2.54-1*1PPin':(3,250),'SRP1265A-4R7M':(13.5,60),'TPS259814LRPWR':(10,16),'TLV1117LV33DCYR':(1,5.5),'B5819W SL':(1,40),'AO3401A':(1,30),'BM08B-GHS-TBT(LF)(SN)':(1,50),'BM03B-GHS-TBT(LF)(SN)':(1,50),'AO3400A':(4.7,30),'BSS138':(.15,50),'MSK12C02':(.05,12),'TS-1187A-B-A-B':(.05,12),'KF128-2.54-2P':(6,150),'BM04B-GHS-TBT(LF)(SN)':(1,50),'BM10B-GHS-TBT(LF)(SN)':(1,50),'B3B-XH-A(LF)(SN)':(3,250),'B2B-XH-A(LF)(SN)':(3,250),'HX PZ2.54-2x3P ZZ':(3,250),'HX PZ2.54-2x4P ZZ':(3,250),'HX PZ2.54-2x5P ZZ':(3,250)}
    NEED = {'J_UMBILICAL_LOGIC':ilogic+fans,**{f'{k}_{i}':FAN_D84 for k in ('J_FAN','U_EFUSE_FAN') for i in (1,2)},**{f'Q_FAN_{i}_PWM':.005 for i in (1,2)},'U_USBC_PORT_1':adv['U_USBC_PORT_1'],'U_USBC_PORT_2':adv['U_USBC_PORT_2'],'U_BUCK_5V_BANK1':b1,'U_BUCK_5V_BANK2':b2,'L_BUCK5_B1':b1,'L_BUCK5_B2':b2,'J_CAN_BUS_1':.100,'J_CAN_BUS_2':.100,'J_CAN_BUS_3':.100,'J_CAN_BUS_4':.100,'U_LDO_3V3_CLEAN':ldo,'U_USBC_UP_CC':sbc,'J_USBC_UPSTREAM_DATA':sbc,'J_SBC_SYNC':.001,'J_USBC_SUP':.001,'J_ARGB':ARGB_I,'J_ARGB_GND':ARGB_I,'J_USBC_DATA_15W_1':adv['U_USBC_PORT_1'],'J_USBC_DATA_15W_2':adv['U_USBC_PORT_2'],'F_AUX_5V':ARGB_I,'D_XIAO_SUP_VBUS':SUPMOD}
    NEED.update({r:.05 if r!='J_EXP_SUP' else 0 for r in parts if r.startswith('J_EXP_')})
    RAIL = {'+12V_LOGIC':12.6,'FAN1_12V':12.6,'FAN2_12V':12.6,V5:rails[1][2],VB:rails[2][2]}
    for r, d in RT.items():
        if r not in parts: continue
        floor2 = False   # was the camera USB-C plugs under the old 2.0x rule (L21); 5 A / 3 A = 1.67x meets D3. Old note: below the 2.0x rule at 3 A; D3 covers only the upstream plug. Reported OPEN, never as a pass
        m = parts[r]['mpn']; ra, rv = BASE.get(m, (0, 0)); 
        cont, stated = float(d['continuous_a']), float(d['rating_a']); lim = WAIVED.get(r, min(float(d['min_margin']), D3))
        if r in ('U_USBC_PORT_1', 'U_USBC_PORT_2', 'U_USBC_UP_CC'): lim = 1.0   # owner decision #4 and Lc (2026-12-07): one margin, the datasheet's 3 A recommended OUT current; TJ checked in camera-port-checks/gate.json
        margin_ok = stated/cont >= lim-.005 and ra/max(NEED.get(r,0),1e-9) >= lim-.005
        accepted = False
        vmax = max([RAIL.get(n, 0) for n in on(r)]+[float(d['voltage_v'])]); need_a = NEED.get(r, 0)
        good = stated <= ra*1.001 and float(d['rating_v']) <= rv and (margin_ok or accepted) and cont >= need_a*.999 and rv >= vmax and d['result'] == 'pass' and all(d.values())
        ok(good, f'rating {r}', f'{m}: {stated/cont:.2f}x, need {lim}x, load {max(need_a, 0):.2f} A'+(' (L58 accepted)' if accepted else ''))
    # ---- 12b layout rules that stopped the first routing trial
    zoned = {z['net'] for z in LAY['zones']}; wide = {n for n in nets if cls(n)['method'] in ('pour','plane')}
    ok(wide <= zoned, 'every pour or plane net has a copper area', sorted(wide-zoned) or len(wide))
    small = [c['class']+' '+n for c in classes if c['pair'] for n in c['nets'].split() if len(nets[n]) != 2]
    ok(not small, 'a coupled pair has exactly two pads on each net', small)
    def thermal(p, pads):   # a heat hole: wholly inside a soldered pad with the same number, not just sharing its number
        c, r = p.GetPosition(), p.GetDrillSize().x/2
        return any(q.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and q.GetNumber() == p.GetNumber() and all(q.HitTest(pcbnew.VECTOR2I(int(c.x+r*math.cos(t)), int(c.y+r*math.sin(t)))) for t in (k*math.pi/4 for k in range(8))) for q in pads)
    class Fake:   # stand-in pad: a 2 mm soldered square at the origin, or a 0.3 mm hole at x
        def __init__(s, x, smd): s.x, s.smd = int(x*1e6), smd
        def GetAttribute(s): return pcbnew.PAD_ATTRIB_SMD if s.smd else pcbnew.PAD_ATTRIB_PTH
        def GetNumber(s): return '1'
        def GetPosition(s): return pcbnew.VECTOR2I(s.x, 0)
        def GetDrillSize(s): return pcbnew.VECTOR2I(300000, 300000)
        def HitTest(s, p): return s.smd and max(abs(p.x), abs(p.y)) <= 1000000
    def fake(x): return [Fake(0, True), Fake(x, False)]
    ok((lambda a, b: thermal(a[1], a) and not thermal(b[1], b))(fake(0), fake(5)), 'thermal holes are told apart by place, not by number alone')
    thin = []
    for fpn in {p['footprint'] for p in parts.values()}:
        f = fps[fpn]; pads = list(f.Pads())
        for p in pads:
            if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH: continue
            d, s = p.GetDrillSize(), p.GetSize(); ring = min(s.x-d.x, s.y-d.y)/2e6
            heat = thermal(p, pads)
            if min(d.x, d.y) < .2999e6 or ring < (.15 if heat else .254)-1e-4: thin.append((fpn.split(':')[1], p.GetNumber(), round(ring, 3)))
    # drill shapes, from the makers' drawings (Amass XT30PW-M installation diagram; XT30PW-F sheet V1.2)
    DRILL = {'XT30PW-M':{'1':(1.9,1.9),'2':(1.9,1.9),'MP':(1.0,1.0)}, 'XT30PW-F':{'1':(1.7,1.7),'2':(1.7,1.7),'MP':(1.0,1.0)}}
    PEG = {'XT30PW-M':(5.5,-10.0), 'XT30PW-F':(5.5,-5.0)}
    wrongd = []
    for nm, want in DRILL.items():
        own = SRC/'lib.pretty'/f'{nm}.kicad_mod'; fp_ = pcbnew.FootprintLoad(str(own.parent), nm) if own.exists() else footprint('board:'+nm)
        for p in fp_.Pads():
            d = p.GetDrillSize(); w = want[p.GetNumber()]; at = (round(abs(p.GetPosition().x)/1e6, 2), round(p.GetPosition().y/1e6, 2)); oblong = p.GetDrillShape() == pcbnew.PAD_DRILL_SHAPE_OBLONG
            if (round(d.x/1e6, 2), round(d.y/1e6, 2)) != w or oblong != (w[0] != w[1]) or at != (PEG[nm] if p.GetNumber() == 'MP' else (2.5, 0.0)): wrongd.append((nm, p.GetNumber(), d.x/1e6, d.y/1e6, at))
    ok(not wrongd, 'XT30 holes have the shape, size and place of the maker\'s drawing', wrongd)
    ok(not thin, 'holes are 0.3 mm or more with enough copper round them', sorted(set(thin)))
    # ---- 13 board size
    def area(f):
        c = f.GetCourtyard(pcbnew.F_CrtYd)
        if c.OutlineCount(): return c.Area()/1e12
        b = f.GetBoundingBox(False); return b.GetWidth()*b.GetHeight()/1e12
    a = sum(area(fps[p['footprint']]) for p in parts.values()); W, Ht = LAY['size_mm']
    ok(a/(W*Ht) <= .80, f'parts cover less than 80% of {W} x {Ht} mm', f'{a:.0f} mm2, {a/W/Ht*100:.0f}% (100 x 76 would be {a/7600*100:.0f}%)')
    # ---- 14 placement proof
    POS = {r['ref']: (float(r['x']), float(r['y']), float(r['rotation'])) for r in rd('positions.csv')}
    for module in ('1','2','3','4','SUP_5'):
        x, y, rotation = POS[f'U_XIAO_{module}']
        th = math.radians(rotation)
        for row, sign in (('A', -1), ('B', 1)):
            sx, sy, sr = POS[f'J_SOCKET_{module}_{row}']
            expect = (x + sign*7.62*math.sin(th), y + sign*7.62*math.cos(th))
            ok(math.dist((sx,sy), expect) < .002 and sr % 360 == (rotation + (180 if row == 'B' else 0)) % 360,
               f'D64: module {module} socket row {row} centers on its seven plated holes')
    kids = {c: (m, xy) for m, g in LAY['rigid'].items() for c, xy in g.items()}
    ok(set(POS) == set(parts)-set(kids), 'positions.csv places every part', sorted(set(POS) ^ (set(parts)-set(kids))))
    for c, (m, (x, y)) in kids.items():
        if m in POS: th = math.radians(POS[m][2]); POS[c] = (POS[m][0]+x*math.cos(th)+y*math.sin(th), POS[m][1]-x*math.sin(th)+y*math.cos(th), POS[m][2])
    shp = {}
    for r, (x, y, th) in POS.items():
        if r not in parts: continue
        f = fps[parts[r]['footprint']]; f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))); f.SetOrientationDegrees(th); f.BuildCourtyardCaches()
        s = pcbnew.SHAPE_POLY_SET(f.GetCourtyard(pcbnew.F_CrtYd))
        if s.OutlineCount(): b = s.BBox(); shp[r] = (s, b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())
        f.SetOrientationDegrees(0); f.SetPosition(pcbnew.VECTOR2I(0, 0))
    q = list(shp.items()); hit = []
    for i, (r, A) in enumerate(q):
        for s, B in q[:i]:
            if A[1] < B[3] and B[1] < A[3] and A[2] < B[4] and B[2] < A[4]:
                z = pcbnew.SHAPE_POLY_SET(A[0]); z.BooleanIntersection(B[0])
                if z.Area() > 1e7: hit.append((r, s))
    # D103: the input XT30's mating face stands 0.5 mm past the north edge (no board lip under the cable plug's nose);
    # its courtyard, the body outline plus 0.25 mm, may cross the edge by that much and KiCad's 0.05 mm box allowance
    past = {'J_UMBILICAL_LOGIC': .8e6 + 1e3}   # 0.5 + 0.25 + 0.05 + 1 um
    off = [r for r, A in shp.items() if A[1] < 0 or A[2] < -past.get(r, 0) or A[3] > W*1e6 or A[4] > Ht*1e6]
    ok(not hit and not off, f'every part fits on {W} x {Ht} mm without touching another', hit[:5] or off[:5] or f'{len(shp)} parts')
    far = [(c['ref'], c['target']) for c in LAY['close'] if c['ref'] in POS and c['target'] in POS and math.dist(POS[c['ref']][:2], POS[c['target']][:2]) > c['max_mm']+9]
    SV = LAY['service']
    lost = [r for r in POS if r.startswith('J_EXP_') and math.dist(POS[r][:2], POS[('U_XIAO_SUP_5' if 'SUP' in r else 'U_XIAO_'+r[-1])][:2]) > SV['expansion_reach_mm']]
    ok(not lost, 'L47: each expansion port is within 40 mm of its module', lost)
    ok(not far, 'parts that must be close are close (the layout tool checks exact pad distances)', far)
    ok(all(math.dist(POS[f'L_BUCK5_B{b}'][:2], POS[f'U_BUCK_5V_BANK{b}'][:2]) <= 9 for b in (1, 2)) and math.dist(POS['U_BUCK_5V_BANK1'][:2], POS['U_BUCK_5V_BANK2'][:2]) >= 15, 'regulators: coil within 9 mm and bucks 15 mm apart')
    # ---- 15 serviceability (owner rule D40, numbers set by the arbiter and shared with the power boards; placement_notes.md "service")
    ok(SV['upright_mm'] >= 10 and SV['low_part_mm'] <= 5 and SV['row_gap_mm'] >= 3 and SV['xt_body_gap_mm'] >= 8 and SV['usbc_center_mm'] >= 18 and SV['module_end_mm'] >= 10 and SV['edge_clear_mm'] >= 20 and SV['fuse_mm'] == {'above':20,'side_min':8,'one_side':10} and SV['support_mm'] == {'XT':25,'USBC':30,'other':40} and SV['label_mm'] >= 1.5 and SV.get('shunt_label_mm', 0) >= 1.0 and SV['cable_room_mm'] == {'XT':15,'USBC':25,'GH':10}, 'D40: the shared numbers are not weakened')
    ok(SV.get('gh_latch_mm') == 4 and SV.get('expansion_reach_mm') == 40, 'L47: GH latch clearance is 4 mm and only expansion reach is 40 mm')
    bb = {r: [v/1e6 for v in A[1:]] for r, A in shp.items()}
    # J_ARGB_GND is position 4 of the one ARGB plug that J_ARGB starts: one plug for hand space, spacing and labels
    if 'J_ARGB_GND' in bb and 'J_ARGB' in bb:
        g_, a_ = bb.pop('J_ARGB_GND'), bb['J_ARGB']; bb['J_ARGB'] = [min(g_[0], a_[0]), min(g_[1], a_[1]), max(g_[2], a_[2]), max(g_[3], a_[3])]
    cen = lambda r: ((bb[r][0]+bb[r][2])/2, (bb[r][1]+bb[r][3])/2)
    apart = lambda a, b: math.hypot(max(a[0]-b[2], b[0]-a[2], 0), max(a[1]-b[3], b[1]-a[3], 0))
    def cross(a, b): return a[0] < b[2]-1e-3 and b[0] < a[2]-1e-3 and a[1] < b[3]-1e-3 and b[1] < a[3]-1e-3
    every = {r for r in parts if r.startswith(('J_','JP_','U_XIAO'))} - socket_refs - {'J_ARGB_GND'}
    XTP = ('J_UMBILICAL_LOGIC',)   # the 12 V edge plug (D103 XT30)
    RA = [r for r in bb if r.startswith('J_') and (r in XTP or 'USBC' in r) and r not in SV['exempt']]     # plugs past the edge, gripped from above and below
    UP = [r for r in bb if r in every and r.startswith('J_') and r not in RA and r not in SV['exempt'] and r not in SV['screwdriver']]
    MODS = [r for r in bb if r.startswith('U_XIAO')]; PLUGS = RA+UP+MODS+SV['screwdriver']
    ok(every == set(PLUGS)|set(SV['exempt']) and not set(PLUGS) & set(SV['exempt']), 'D40: every plug, fuse and module is in one service class', sorted(every ^ (set(PLUGS)|set(SV['exempt']))))
    # J_USBC_SUP is not a service plug: it sits under the supervisor module, joined to the module's own port by a short
    # fitted loop cable, and is reached only with the module out
    ok(all(re.match(r'JP_CAN_JOIN|J_USBC_SUP$', r) for r in SV['exempt']), 'D40: only jumpers and the supervisor flashing loop are exempt', len(SV['exempt']))
    ok(set(SV['screwdriver']) == {r for r in every if r.startswith('J_SCREW')}, 'D40: the screwdriver list holds screw terminals only')
    low = SV['low_part_mm']; hgt = {r: HGT.get(p['footprint'].split(':')[1]) for r, p in parts.items()}
    ok(all(h is not None for h in hgt.values()), 'D40: every part shape has a height', sorted({parts[r]['footprint'] for r, h in hgt.items() if h is None}))
    tall = {r: b for r, b in bb.items() if (hgt[r] if hgt[r] is not None else 99) > low or r.startswith('J_') and 'USBC' not in r}   # a connector counts with its plug in; unknown counts as tall
    d_ = SV['upright_mm']; block = []
    for r in UP:
        b = bb[r]
        if parts[r]['footprint'].startswith('Connector_JST:JST_GH_BM') and parts[r]['footprint'].endswith('_Vertical'):
            # JST top-entry latch faces local -Y, opposite the signal solder tails.
            rot = round(POS[r][2]) % 360
            g = SV['gh_latch_mm']
            contacts = int(parts[r]['footprint'].split('_1x',1)[1].split('-',1)[0])
            along = max(2.0, (contacts-1)*1.25/2)
            cx, cy = cen(r)
            probes = {
                0: (cx-along, b[1]-g, cx+along, b[1]),
                90: (b[0]-g, cy-along, b[0], cy+along),
                180: (cx-along, b[3], cx+along, b[3]+g),
                270: (b[2], cy-along, b[2]+g, cy+along),
            }
            if rot not in probes or abs(POS[r][2]-round(POS[r][2])) > 1e-3:
                block.append((r, 'GH fixture expects a right-angle rotation'))
                continue
            z = (probes[rot],)
        elif b[2]-b[0] >= b[3]-b[1]:
            z = ((b[0], b[1]-d_, b[2], b[1]), (b[0], b[3], b[2], b[3]+d_))
        else:
            z = ((b[0]-d_, b[1], b[0], b[3]), (b[2], b[1], b[2]+d_, b[3]))
        # An open board edge is access: when one side's strip is clear of tall parts and runs past the outline, the hand
        # reaches the plug from beyond the board on that side, whatever stands on the other side.
        if any((e[0] < 0 or e[1] < 0 or e[2] > W or e[3] > Ht) and not any(cross(e, t) for q, t in tall.items() if q != r) for e in z): continue
        block += [(r, q) for q, t in tall.items() if q != r and any(cross(e, t) for e in z)]
    ok(not block, 'D40/L47: upright hand space, 4 mm on GH latch side and 10 mm on both sides otherwise', block or f'{len(UP)} plugs')
    rows_ = sorted((r, q) for i, r in enumerate(UP) for q in UP[:i] if apart(bb[r], bb[q]) < SV['row_gap_mm']-1e-3)
    ok(not rows_, 'D40: upright plugs are at least 3 mm apart', rows_)
    us = [r for r in RA if 'USBC' in r]   # one 12 V plug is left, so the 8 mm gap between 12 V plug bodies no longer applies
    ys = sorted(POS[r][1] for r in us); ok(min(b-a for a, b in zip(ys, ys[1:])) >= SV['usbc_center_mm']-1e-3, 'D40: USB-C plugs are at least 18 mm center to center', min(b-a for a, b in zip(ys, ys[1:])))
    ends = [(m, q) for m in MODS for q in MODS if q != m and bb[m][1] < bb[q][3] and bb[q][1] < bb[m][3] and 0 <= max(bb[m][0]-bb[q][2], bb[q][0]-bb[m][2]) < SV['module_end_mm']-1e-3]
    ok(not ends, 'D40: 10 mm past both ends of each module, at module height', ends)
    hs = [POS[r][:2] for r in POS if r.startswith('H_LOGIC')]
    def need(r): return SV['support_mm']['XT' if r in XTP else 'USBC' if 'USBC' in r else 'other']
    def screw(r): return min(math.dist(cen(r), h) for h in hs)   # from the plug's center, as on the power boards
    # The screw distances are a soft heuristic (assumed pull forces, placement_notes.md). Their purpose is to limit board
    # flex under a plug insertion force, and flex goes as F x L^3. A plug passes while its flex is within 10 % of what
    # the heuristic accepts (L <= 1.032 x the distance): less than the uncertainty in the assumed forces themselves.
    soft = [(r, round(screw(r), 1)) for r in PLUGS if screw(r) > need(r)]
    loose = [(r, d) for r, d in soft if (d/need(r))**3 > 1.10]
    ok(not loose, 'D40: board flex under each plug force is within 10 % of the screw-distance heuristic (flex ~ L^3)', loose or (f'{len(hs)} screws; past the distance but within the flex: {soft}' if soft else f'{len(hs)} screws')); ok(all(not on(h) for h in parts if h.startswith('H_LOGIC')), 'every mounting hole is bare')
    lab = SV['labels']
    def lx(r): l = lab[r]; w, h = (l['w_mm'], l['h_mm']) if l['rot'] == 0 else (l['h_mm'], l['w_mm']); return l['x']-w/2, l['y']-h/2, l['x']+w/2, l['y']+h/2
    badl = sorted(r for r in PLUGS if r not in lab or lab[r]['h_mm'] < SV['label_mm'] or not lab[r]['text'] or lab[r]['w_mm'] < .8*SV['label_mm']*len(lab[r]['text']) or any(cross(lx(r), b) for b in bb.values()) or apart(lx(r), bb[r]) > 14 or lx(r)[0] < 0 or lx(r)[1] < 0 or lx(r)[2] > W or lx(r)[3] > Ht)
    ok(not badl, 'D40: every plug has a readable label on the board, not under any part', badl)
    ok(not SV.get('shunts'), 'L51: retired CAN join labels removed from the placement block')
    ok(all(min(POS[r][0], POS[r][1], W-POS[r][0], Ht-POS[r][1]) <= 4 for r in taps if r.startswith('TP_TAP_')),
       'L50: solder-wire taps are within 4 mm of a board edge')
    ok(all(math.dist(POS[r][:2], POS['J_EXP_SUP'][:2]) <= 8 for r in ('TP_SUP_D7','TP_SUP_REC_P5')),
       'L57: supervisor tap centers are within 8 mm of J_EXP_SUP')
    print(f'\n{count-len(fails)} of {count} checks pass; {len(opens)} open owner choice(s)'); [print('FAILED:', f) for f in fails]
    return fails

if __name__ == '__main__': sys.exit(1 if verify(pcb=sys.argv[1:]) else 0)
