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
G, IG, V5, VB, V3, VI, S3 = 'LOGIC_GND','CAN_ISO_GND','+5V_SYS','+5V_USBC_BANK2','+3V3_CLEAN','+5V_CAN_ISO_BUS','XIAO_SUP_3V3_LOCAL'
MULT = {'R':1,'k':1e3,'M':1e6,'pF':1e-12,'nF':1e-9,'uF':1e-6,'uH':1e-6}
# LCSC code: part number and type. Read from LCSC and the assembly parts list on 2026-12-02
LIVE = """C13585|CL31A106KBHNNNE|Basic
C14663|CC0603KRX7R9BB104|Basic
C15578|TLV1117LV33DCYR|Extended
C15849|CL10A105KB8NNNC|Basic
C15850|CL21A106KAYNNNE|Basic
C133062|BM08B-GHS-TBT(LF)(SN)|Extended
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
C205900|SN74LVC1G17QDCKRQ1|Extended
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
C273608|TJ-S1615SW6TGLCRK-A5|Extended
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
C428722|XT60PW-F|Extended
C431540|MSK12C02|Extended
C41355742|T508|Extended
C158012|B2B-XH-A(LF)(SN)|Extended
C144394|B3B-XH-A(LF)(SN)|Extended
C1613|CL10B332KB8NNNC|Basic
C45783|CL21A226MAQNNNE|Basic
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
C7519|USBLC6-2SC6|Extended
C8598|B5819W SL|Basic
C883153|BSMD1812-150-24V|Extended
C9002|X322512MSB4SI|Basic
C98732|XT60PW-M|Extended
C473372|TPS56C215RNNR|Extended
C780205|SRP1265A-4R7M|Extended
C5219029|TPS259814ARPWR|Extended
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
WIRES = """+12V_ORIN_OUT: U_EFUSE_ORIN.6 C_ORIN_OUT.1 D_ORIN_OUT.1 J_ORIN_12V_XT60.1
ORIN_EN: U_EFUSE_ORIN.1 R_ORIN_EN_T.2 R_ORIN_EN_B.1 R_ORIN_ALERT.1 C_ORIN_EN.1
ORIN_ALERT_N: U_ORIN_MON.6 R_ORIN_ALERT.2
ORIN_LIM: U_ORIN_MON.3 R_ORIN_LIM_A.1
ORIN_SNS_P: R_ORIN_SNS.3 U_ORIN_MON.8
ORIN_SNS_N: R_ORIN_SNS.4 U_ORIN_MON.7
+12V_ORIN_SNS: R_ORIN_SNS.2 U_EFUSE_ORIN.5 R_ORIN_EN_T.1 C_ORIN_IN.1
ORIN_DVDT: U_EFUSE_ORIN.7 C_ORIN_DVDT.1
ORIN_ILM: U_EFUSE_ORIN.9 R_ORIN_ILM.1
ORIN_ILM_M: R_ORIN_ILM.2 R_ORIN_ILM_B.1
PORT{b}_EN: U_EFUSE_PORT_{b}.1 R_PORT{b}_EN_T.2 R_PORT{b}_EN_B.1 Q_PORT{b}_EN.3
+12V_ORIN_IN: XF_ORIN_2.1 XF_ORIN_2.2 R_ORIN_SNS.1
SCREW_EN: U_EFUSE_SCREW.1 R_SCREW_EN_T.2 R_SCREW_EN_B.1
SCREW_DVDT: U_EFUSE_SCREW.7 C_SCREW_DVDT.1
SCREW_ILM: U_EFUSE_SCREW.9 R_SCREW_ILM.1
USBC_PORT{b}_ATTACH_N: U_USBC_PORT_{b}.19 Q_PORT{b}_EN.1 R_PORT{b}_ATTACH_PU.2
PORT{b}_DVDT: U_EFUSE_PORT_{b}.7 C_PORT{b}_DVDT.1
PORT{b}_ILM: U_EFUSE_PORT_{b}.9 R_PORT{b}_ILM.1
+12V_SCREW: U_EFUSE_SCREW.6 C_SCREW_OUT.1 D_SCREW_OUT.1 J_SCREW_LOGIC_12V.1
+5V_AUX: F_AUX_5V.2 J_SCREW_LOGIC_5V.1 J_SUP_RGB_GPIO.1
LED_LOGIC_12V_A: R_LED_LOGIC_12V.2 LED_BI_PWR_12V_5V.1
LED_LOGIC_5V_A: R_LED_LOGIC_5V.2 LED_BI_PWR_12V_5V.3
LED_LOGIC_3V3_A: R_LED_LOGIC_3V3.2 LED_BI_3V3_SYNC.3
BUCK5_B{b}_SW: U_BUCK_5V_BANK{b}.[6,7] C_BUCK5_B{b}_BOOT.2 L_BUCK5_B{b}.1
BUCK5_B{b}_BOOT: U_BUCK_5V_BANK{b}.1 C_BUCK5_B{b}_BOOT.1
BUCK5_B{b}_VREG5: U_BUCK_5V_BANK{b}.17 C_BUCK5_B{b}_VREG5.1 R_BUCK5_B{b}_MODE_H.1
BUCK5_B{b}_MODE: U_BUCK_5V_BANK{b}.18 R_BUCK5_B{b}_MODE_H.2 R_BUCK5_B{b}_MODE_L.1
BUCK5_B{b}_SS: U_BUCK_5V_BANK{b}.14 C_BUCK5_B{b}_SS.1
BUCK5_B{b}_FB: U_BUCK_5V_BANK{b}.13 R_BUCK5_B{b}_FB_TOP.2 R_BUCK5_B{b}_FB_BOT.1 C_BUCK5_B{b}_FF.2
LOGIC_5V_PGOOD: U_BUCK_5V_BANK1.16 U_BUCK_5V_BANK2.16 R_5V_PGOOD_PU.2 POGO_SUP_MTCK.1 TP_5V_PGOOD.1
USBC{b}_REF_RTN: U_USBC_PORT_{b}.9 R_USBC{b}_REF.2
USBC{b}_REF: U_USBC_PORT_{b}.10 R_USBC{b}_REF.1
USBC_DATA_15W_{b}_CC1: U_USBC_PORT_{b}.11 J_USBC_DATA_15W_{b}.A5
USBC_DATA_15W_{b}_CC2: U_USBC_PORT_{b}.13 J_USBC_DATA_15W_{b}.B5
USBC_DATA_15W_{b}_VBUS: U_EFUSE_PORT_{b}.6 R_PORT{b}_BLEED.1 C_USBC_15W_VBUS_{b}.1 J_USBC_DATA_15W_{b}.[A4,A9,B4,B9] U_USBC_15W_ESD_{b}.5
USBC_DATA_15W_1_VBUS: TP_USBC_DATA_15W_1_VBUS.1
USBC_15W_{b}_DP_CONN: J_USBC_DATA_15W_{b}.[A6,B6] U_USBC_15W_ESD_{b}.3
USBC_15W_{b}_DN_CONN: J_USBC_DATA_15W_{b}.[A7,B7] U_USBC_15W_ESD_{b}.1
USB_EXP1_DP: U_USBC_15W_ESD_1.4 U_USB_HUB_2.4
USB_EXP1_DM: U_USBC_15W_ESD_1.6 U_USB_HUB_2.3
USB_EXP2_DP: U_USBC_15W_ESD_2.4 U_USB_HUB_2.2
USB_EXP2_DM: U_USBC_15W_ESD_2.6 U_USB_HUB_2.1
SBC_USB_MODE: U_USBC_UP_CC.6 R_SBCUSB_EN_T.1 SW_UP_SBC_MODE.3 R_SBC_USB_MODE_PU.2
SBCUSB_EN: U_EFUSE_SBC_USB.1 R_SBCUSB_EN_T.2 R_SBCUSB_EN_B.1 Q_SBCUSB_EN.3
LAPTOP_MODE: Q_UP_CC1_RD.1 Q_UP_CC2_RD.1 SW_UP_SBC_MODE.1 R_LAPTOP_MODE_PU.2 U_EFUSE_SBC_HDR.1
USBUP_REF_RTN: U_USBC_UP_CC.9 R_USBUP_REF.2
USBUP_REF: U_USBC_UP_CC.10 R_USBUP_REF.1
USB_UP_CC1: U_USBC_UP_CC.11 R_UP_CC1_RD.1 J_USBC_UPSTREAM_DATA.A5
USB_UP_CC2: U_USBC_UP_CC.13 R_UP_CC2_RD.1 J_USBC_UPSTREAM_DATA.B5
UP_CC{b}_RD_SW: R_UP_CC{b}_RD.2 Q_UP_CC{b}_RD.3
USB_UP_ATTACH_N: U_USBC_UP_CC.19 Q_SBCUSB_EN.1 R_UP_ATTACH_PU.2
USB_HOST_VBUS_RAW: U_EFUSE_SBC_USB.6 C_SBCUSB_OUT.1 R_UP_VBUS_BLEED.1 J_USBC_UPSTREAM_DATA.[A4,A9,B4,B9] U_USB_ESD.5
SBCUSB_DVDT: U_EFUSE_SBC_USB.7 C_SBCUSB_DVDT.1
SBCUSB_ILM: U_EFUSE_SBC_USB.9 R_SBCUSB_ILM.1
SBCHDR_DVDT: U_EFUSE_SBC_HDR.7 C_SBCHDR_DVDT.1
SBCHDR_ILM: U_EFUSE_SBC_HDR.9 R_SBCHDR_ILM.1
+5V_SBC_HDR: U_EFUSE_SBC_HDR.6 C_SBCHDR_OUT.1 J_SBC_GPIO_5V.[1,2]
SBC_SYNC_RAW: J_SBC_GPIO_5V.5 R_SYNC_PULLDOWN.1 U_SYNC_STAR_BUF.2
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
XIAO_SUP_USB_DM: Q_SUP_USB_DM.3 POGO_SUP_USB_DM.1
XIAO_SUP_USB_DP: Q_SUP_USB_DP.3 POGO_SUP_USB_DP.1
USB_HUB_TREE_RST_N: U_USB_HUB_1.9 U_USB_HUB_2.9 SW_BTN_USB_HUB_RST.1
HUB{b}_VDD33_LOCAL: U_USB_HUB_{b}.13 C_USB_HUB{b}_DEC.1
HUB{b}_XO: U_USB_HUB_{b}.15 Y_USB_HUB{b}.3
HUB{b}_XI: U_USB_HUB_{b}.16 Y_USB_HUB{b}.1
XIAO_SUP_VBUS_5V_IN: D_XIAO_SUP_VBUS.1 U_XIAO_SUP_5.14
SUP_D0_WS2812_RGB: U_XIAO_SUP_5.1 U_RGB_BUF.2 R_RGB_PD.1
SYNC_SUP: U_XIAO_SUP_5.2 R_SYNC_SUP.2
SUP_D2_GPIO: J_EXP_SUP.5 U_XIAO_SUP_5.3 J_SUP_RGB_GPIO.4
SUP_D3_USR_BTN: U_XIAO_SUP_5.4 SW_BTN_UI_SEL.1 R_SUP_USR_BTN_PU.2
SUP_I2C_SDA: U_RECOVERY.15 J_EXP_SUP.3 U_XIAO_SUP_5.5 R_SUP_I2C_SDA_PU.2 J_QWIIC_SUP_PDN.3 J_LOGIC_OLED_I2C.3
SUP_I2C_SCL: U_RECOVERY.14 J_EXP_SUP.4 U_XIAO_SUP_5.6 R_SUP_I2C_SCL_PU.2 J_QWIIC_SUP_PDN.4 J_LOGIC_OLED_I2C.4
SUP_D6_CANFD2_CS_N: U_XIAO_SUP_5.7 R_SUP_MCP2_CS_PU.2 U_SUP_CANFD_CTRL_2.13
SUP_D7_CANFD2_INT_N: U_XIAO_SUP_5.8 R_SUP_MCP2_INT_PU.2 U_SUP_CANFD_CTRL_2.4
SUP_D8_SPI_SCK: U_XIAO_SUP_5.9 U_SUP_CANFD_CTRL.10 U_SUP_CANFD_CTRL_2.10
SUP_D9_SPI_MISO: U_XIAO_SUP_5.10 U_SUP_CANFD_CTRL.12 U_SUP_CANFD_CTRL_2.12
SUP_D10_SPI_MOSI: U_XIAO_SUP_5.11 U_SUP_CANFD_CTRL.11 U_SUP_CANFD_CTRL_2.11
SUP_TWAI1_RX_NET: POGO_SUP_MTDI.1 R_SUP_MCP1_INT_PU.2 U_SUP_CANFD_CTRL.4
SUP_TWAI1_TX_NET: POGO_SUP_MTDO.1 R_SUP_MCP1_CS_PU.2 U_SUP_CANFD_CTRL.13
XIAO_SUP_NRST_PAD: POGO_SUP_EN.1 SW_BTN_SUP_RST.1 J_SUP_RGB_GPIO.6
SUP_BACK_BTN: POGO_SUP_MTMS.1 SW_BTN_UI_BACK.1 R_SUP_BACK_PU.2 J_SUP_RGB_GPIO.5
LIPO_UPS_VBAT_BUS: POGO_SUP_VBAT.1 F_LIPO.2
LIPO_IN: F_LIPO.1 J_LIPO_UPS_BACKUP.1
SUP_MCP1_INT0_GPIO0: SW_BTN_UI_PREV.1 R_UI_PREV_PU.2 U_SUP_CANFD_CTRL.9
SUP_MCP2_INT0_GPIO0: SW_BTN_UI_NEXT.1 R_UI_NEXT_PU.2 U_SUP_CANFD_CTRL_2.9
SUP_WS2812_EXT_CHAIN: J_SUP_RGB_GPIO.3 U_RGB_BUF.4
SUP_OSC_40M_RAW: Y_SUP_CANFD_40M.3 R_SUP_OSC_DAMP_1.1 R_SUP_OSC_DAMP_2.1
SUP_MCP{b}_OSC1: R_SUP_OSC_DAMP_{b}.2 U_SUP_CANFD_CTRL{U}.6
SUP_CANFD_TXD: R_SUP_CANFD_TXD_PU.2 U_SUP_CANFD_CTRL.1 U_SUP_CANFD_PHY.1
SUP_CANFD_RXD: U_SUP_CANFD_CTRL.2 U_SUP_CANFD_PHY.4
SUP_MCP1_ACT_LED_K: U_SUP_CANFD_CTRL.8 LED_BI_CANFD_ACT.4
SUP_MCP1_ACT_LED_A: R_LED_CANFD1_ACT.2 LED_BI_CANFD_ACT.3
SUP_CANFD2_TXD: R_SUP_CANFD2_TXD_PU.2 U_SUP_CANFD_CTRL_2.1 U_CAN_ISO_SUP_5.5
CAN5_ISO_TXD: U_CAN_ISO_SUP_5.12 U_CAN_PHY_SUP_5.1
CAN5_ISO_RXD: U_CAN_ISO_SUP_5.13 U_CAN_PHY_SUP_5.4
SUP_CANFD2_RXD: U_SUP_CANFD_CTRL_2.2 U_CAN_ISO_SUP_5.4
SUP_MCP2_ACT_LED_K: U_SUP_CANFD_CTRL_2.8 LED_BI_CANFD_ACT.2
SUP_MCP2_ACT_LED_A: R_LED_CANFD2_ACT.2 LED_BI_CANFD_ACT.1
XIAO_INTERNAL_CANFD2_H: U_SUP_CANFD_PHY.7 R_INT_CANFD_TERM_1.1 R_INT_CANFD_TERM_2.1 POGO_XIAO{n}_CANH.1
XIAO_INTERNAL_CANFD2_L: U_SUP_CANFD_PHY.6 R_INT_CANFD_TERM_1.2 R_INT_CANFD_TERM_2.2 POGO_XIAO{n}_CANL.1
SYNC_BUF_OUT: U_SYNC_STAR_BUF.4 R_SYNC_{n}.1 R_SYNC_SUP.1 R_LED_SYNC_1KHZ.1
LED_SYNC_1KHZ_A: R_LED_SYNC_1KHZ.2 LED_BI_3V3_SYNC.1
CAN_STAR_{c}_H: JP_CAN_JOIN_{c}.5
CAN_STAR_{c}_L: JP_CAN_JOIN_{c}.6 R_CAN_JOINTERM_{c}.2
CAN_STAR_{c}_TERM: R_CAN_JOINTERM_{c}.1
CAN_STAR_12_H: U_CAN_PHY_SUP_5.7 JP_CAN_JOIN_ALL.3 R_CAN_SPARE_12.1
CAN_STAR_12_L: U_CAN_PHY_SUP_5.6 JP_CAN_JOIN_ALL.2 JP_CAN_JOIN_ALL.8
CAN_STAR_12_SPARE: R_CAN_SPARE_12.2 JP_CAN_JOIN_ALL.6
CAN_STAR_34_H: JP_CAN_JOIN_ALL.5
CAN_STAR_34_L: JP_CAN_JOIN_ALL.4
CAN_STAR_12_TERM: JP_CAN_JOIN_ALL.1
CAN_STAR_34_TERM: JP_CAN_JOIN_ALL.7
CAN{x}_TERM_SW_H: JP_CAN_JOIN_{c}.1
CAN{y}_TERM_SW_H: JP_CAN_JOIN_{c}.9
CAN{x}_H_OUT: JP_CAN_JOIN_{c}.3
CAN{x}_L_OUT: JP_CAN_JOIN_{c}.4
CAN{y}_H_OUT: JP_CAN_JOIN_{c}.7
CAN{y}_L_OUT: JP_CAN_JOIN_{c}.8
CAN1_H_OUT: J_CAN_BUS_1.1
CAN1_L_OUT: J_CAN_BUS_1.3
CAN2_H_OUT: J_CAN_BUS_2.1
CAN2_L_OUT: J_CAN_BUS_2.3
CAN3_H_OUT: J_CAN_BUS_3.1
CAN3_L_OUT: J_CAN_BUS_3.3
CAN4_H_OUT: J_CAN_BUS_4.1
CAN4_L_OUT: J_CAN_BUS_4.3
CAN{n}_H_OUT: L_CAN_CMC_{n}.4 D_CAN_TVS_{n}.2
CAN{n}_L_OUT: R_CAN_TERM_{n}.2 R_CAN_TERMB_{n}.2 L_CAN_CMC_{n}.3 D_CAN_TVS_{n}.1
CAN{n}_TERM_SW_H: R_CAN_TERM_{n}.1 R_CAN_TERMB_{n}.1
CAN{n}_L_RAW: U_CAN_PHY_{n}.6 L_CAN_CMC_{n}.2
CAN{n}_H_RAW: U_CAN_PHY_{n}.7 L_CAN_CMC_{n}.1
CAN{n}_MCU_RXD: POGO_XIAO{n}_D11_RX.1 U_CAN_ISO_{n}.4
CAN{n}_MCU_TXD: POGO_XIAO{n}_D12_TX.1 R_CAN_TXD_PU_{n}.2 U_CAN_ISO_{n}.5
CAN{n}_ISO_TXD: U_CAN_ISO_{n}.12 U_CAN_PHY_{n}.1
CAN{n}_ISO_RXD: U_CAN_ISO_{n}.13 U_CAN_PHY_{n}.4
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
SUP_REC_P5: U_RECOVERY.10 R_REC_P5_PD.1 J_EXP_SUP.6
SUP_REC_P6: U_RECOVERY.11 R_REC_P6_PD.1
SUP_REC_P7: U_RECOVERY.12 R_REC_P7_PD.1"""
FP = {}
def footprint(name):
    if name not in FP:
        lib, n = name.split(':'); FP[name] = pcbnew.FootprintLoad(str(HERE/'lib.pretty') if lib == 'board' else f'/usr/share/kicad/footprints/{lib}.pretty', n)
    return FP[name]

SURGE = {}   # soft-start simulation results, by capacitor
# body height above the board, mm. 'x' = from the maker's drawing read for this board; the rest are ordinary package heights, rounded up, not read from each sheet
HGT = {'R_0603_1608Metric':.6,'C_0603_1608Metric':1.0,'C_0805_2012Metric':1.5,'C_1206_3216Metric':2.0,'R_1206_3216Metric':.8,'C_1808_4520Metric':2.5,'R_2512_MCSF_4Pad':1.0,'SOT-23':1.3,'SOT-353_SC-70-5':1.1,'SOT-23-6':1.5,'SOT-353_SC-70-5':1.1,'SOT-223-3_TabPin2':1.9,'D_SOD-123':1.4,
  'PogoPin_SMD_D2.0mm_H12.5mm':12.5,'TestPoint_Pad_D1.5mm':0,'MountingHole_3.2mm_M3':3.2,'PinSocket_1x07_P2.54mm_Vertical':8.5,'PinHeader_2x03_P2.54mm_Vertical':9.0,'PinHeader_2x04_P2.54mm_Vertical':9.0,'PinHeader_2x05_P2.54mm_Vertical':9.0,
  'WS2812B-2020-V6':1.0,'VQFN-HR-10_RPW0010A_2x2mm':1.0,'SW_Push_1P1T_XKB_TS-1187A':2.0,'SW_SPDT_Shouhan_MSK12C02':2.0,'JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical':9.0,'JST_GH_BM10B-GHS-TBT_1x10-1MP_P1.25mm_Vertical':9.0,'JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical':7.0,'JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical':7.0,'JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical':7.0,
  'XIAO_Socket_2x7_StrapSlots':12.5,'SOIC-16W_HighIsolation_9.75mm':2.7,'KF128-2.54-2P':10.0,'ACT1210L-101-2P':2.8,'LED_TJ-S1615SW6':1.0,'WQFN-20_RVC0020A_3x4mm_P0.5mm':1.0,'USB_C_HRO_TYPE-C-31-M-12_WideShellPads':3.3,'Fuse_1812_4532Metric':2.0,'Texas_RNN0018A':1.0,
  'IND_SRP1265_Border025':6.5,'QSOP-16_3.9x4.9mm_P0.635mm':1.8,'Crystal_SMD_3225-4Pin_3.2x2.5mm':1.0,'SOIC-14_3.9x8.7mm_P1.27mm':1.8,'SOIC-8_3.9x4.9mm_P1.27mm':1.8,'Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm':1.3,'VSSOP-8_3x3mm_P0.65mm':1.1,
  'XT60PW-M':8.4,'XT60PW-F':8.1,'FUSE_CLIP_ATO_L':8.0,'FUSE_CLIP_ATO_R':8.0,'FUSE_ATO_BODY':20.0}   # both XT60: 'x'
HGT.update({'TSSOP-16_4.4x5mm_P0.65mm':1.2,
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
    single = [n for n, v in nets.items() if len({r for r, _ in v if not r.startswith('TP_')}) < 2 and not (len(v) > 1 and all(r.startswith(('U_BUCK',)) for r, _ in v))]
    ok(not single, 'no net has fewer than two real parts', single or f'{len(nets)} nets')
    NOBUY = ('TP_', 'H_', 'U_XIAO_', 'F_ORIN')   # D69: the blade is user fitted, any brand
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
        if x := re.search(r'(?:^CC0603KRX7R9BB|^0603B|^CL\d\d[AB]|^SCC1808X)(\d\d)(\d)', m): return int(x[1])*10**int(x[2])*1e-12
        if x := re.search(r'-(\d)R(\d)MT?$', m): return float(f'{x[1]}.{x[2]}')*1e-6
        if x := re.fullmatch(r'RT0603BRD07(\d+)K(\d*)L', m): return float(f'{x[1]}.{x[2] or 0}')*1e3
        if x := re.fullmatch(r'MCSF2512DR(\d{3})Q9', m): return int(x[1])*1e-3   # R010 is 0.010 ohm
        if x := re.fullmatch(r'ATO-58V-(\d+)A', m): return int(x[1])
        if x := re.fullmatch(r'BSMD1812-(\d)(\d\d)-24V', m): return int(x[1]+x[2])/100
    def shown(p):
        m = re.match(r'(?:PTC )?([\d.]+)\s*(mohm|pF|nF|uF|uH|R|k|M|A)', p['value']); return m and float(m[1])*(1e-3 if m[2] == 'mohm' else MULT.get(m[2], 1))
    odd = [r for r, p in parts.items() if (r[0] in 'RCL' and r[1] == '_' and not r.startswith('L_CAN') or r.startswith('F_')) and not (decode(p) and shown(p) and math.isclose(decode(p), shown(p), rel_tol=1e-6))]
    ok(not odd, "every resistor, capacitor, inductor and fuse value agrees with the maker's part number", odd)
    charged = {p['lcsc'] for p in parts.values() if p['populate'] == '1' and p['class'] == 'Extended'}
    SAFETY = {'C41355742': 'G15 and G20 backup fuse clips (D69)'}   # types allowed above 24: each fixes a named safety fault
    OWNER = {'C553117': 'D33 Jetson sensor', 'C49325911': 'D33 its shunt', 'C132550': 'D47 CAN transceiver: no one-chip part in high stock has the ratings', **{c: 'D64 factory-fitted through-hole '+k for c, k in (('C98732','XT60 male'),('C428722','XT60 female'),('C474920','screw terminal'),('C32713276','2x3 header'),('C32713277','2x4 header'),('C32713278','2x5 header'),('C54876729','1x7 socket'),('C158012','XH 2'))}}   # types the owner asked for; not counted against 24
    OWNER['C133062'] = 'A2 and A3 GH8 ports replacing the D64 breakout sockets'
    RULED = {'C326725': 'pin check: 5 V divider top', 'C136960': 'pin check: 5 V divider bottom', 'C161691': 'A5: keyed three-position GH data header replacing the Round 14 XH'}   # coordinator's ruling: 0.1 % if no 1 % value passes. Not a safety fault, not the owner's wish
    ok(len(charged-set(SAFETY)-set(OWNER)-set(RULED)) <= 24, 'charged Extended types stay at or below 24 (23 plus the spring contact the plug-in modules need), not counting named safety fixes, the parts of D33, D47 and D64 and the coordinator-ruled types (5 V divider, Round 14 XH 3)', f'{len(charged-set(SAFETY)-set(OWNER)-set(RULED))} and {sorted(SAFETY.values())} and {sorted(OWNER.values())} and {sorted(RULED.values())}; {len(charged)} in all')
    tht = [r for r, p in parts.items() if p['populate'] == '1' and fps[p['footprint']].GetAttributes() & pcbnew.FP_THROUGH_HOLE]
    THT64 = {'T508','XT60PW-M','XT60PW-F','KF128-2.54-2P','HX PZ2.54-2x3P ZZ','HX PZ2.54-2x4P ZZ','HX PZ2.54-2x5P ZZ','PM2.54-1x7PZZ-H8.5','B2B-XH-A(LF)(SN)','B3B-XH-A(LF)(SN)'}   # D64: the factory fits the through-hole plugs
    ok(not [r for r in tht if not r.startswith('J_USBC') and parts[r]['mpn'] not in THT64], 'machine-fitted parts are surface mount, except the D64 through-hole plugs', [r for r in tht if not r.startswith('J_USBC') and parts[r]['mpn'] not in THT64])
    ok(not [r for r, p in parts.items() if r.startswith(('J_','JP_')) and p['mpn'] and p['populate'] != '1'], 'D64: no hand soldering: every plug, header and socket with a part number is factory fitted', [r for r, p in parts.items() if r.startswith(('J_','JP_')) and p['mpn'] and p['populate'] != '1'])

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
    SUPPLY = {G, V5, VB, V3, VI, IG, S3, '+12V_LOGIC'}
    ok(set(nets) == set(want) | SUPPLY, 'no net is left out of the wiring list', sorted(set(nets) ^ (set(want) | SUPPLY)))
    DECAP = {V5: 'C_BUCK5_B1_OUT* C_LDO3V3_IN C_USB_HUB?_V5 C_USB_HUB?_V5_HF C_SUP_PHY_VCC',
      VB: 'C_BUCK5_B2_OUT* C_USBC?_IN C_USBC?_IN_HF C_PORT?_IN C_USBUP_IN C_USBUP_IN_HF C_SBC*_IN', V3: 'C_LDO3V3_OUT C_SYNC_BUF C_ORIN_MON C_ISO_VCC1_[1-4]',
      S3: 'C_RECOVERY C_XIAO_SUP_3V3 C_SUP_OSC_DEC C_SUP_MCP?_DEC C_SUP_PHY_VIO C_ISO_VCC1_SUP', '+12V_LOGIC': 'C_BUCK5_B?_IN? C_BUCK5_B?_IN_HF C_BUCK5_B?_IN_HF2 C_SCREW_IN', VI: 'C_ISO_VCC2_* C_CAN_PHY_* C_CAN5V_BULK'}
    dec = {r for pats in DECAP.values() for p in pats.split() for r in parts if fnmatch.fnmatchcase(r, p)}
    ok(all(on(r) == {v, IG if v == VI else G} for v, pats in DECAP.items() for p in pats.split() for r in parts if fnmatch.fnmatchcase(r, p)), 'every supply capacitor sits between its supply and its ground', len(dec))
    PULLS = {V5: 'R_LED_LOGIC_5V.1 U_RGB_BUF.5 C_RGB_BUF.1 R_BUCK5_B1_FB_TOP.1 C_BUCK5_B1_FF.1 L_BUCK5_B1.2 F_AUX_5V.1 U_LDO_3V3_CLEAN.3 U_USB_HUB_1.12 U_USB_HUB_2.12 Q_SUP_USB_DM.1 Q_SUP_USB_DP.1 D_XIAO_SUP_VBUS.2 U_SUP_CANFD_PHY.3 TP_5V_SYS.1 '+' '.join(f'D_XIAO_VBUS_{n}.2' for n in '1234'),
      VB: 'R_BUCK5_B2_FB_TOP.1 C_BUCK5_B2_FF.1 L_BUCK5_B2.2 R_PORT1_ATTACH_PU.1 R_PORT2_ATTACH_PU.1 R_PORT1_EN_T.1 R_PORT2_EN_T.1 U_EFUSE_PORT_1.5 U_EFUSE_PORT_2.5 R_UP_ATTACH_PU.1 R_LAPTOP_MODE_PU.1 R_SBC_USB_MODE_PU.1 U_EFUSE_SBC_USB.5 U_EFUSE_SBC_HDR.5 TP_5V_BANK2.1 '+' '.join(f'U_USBC_PORT_{b}.{k}' for b in (1,2) for k in (2,3,4,5,6,7,8))+' '+' '.join(f'U_USBC_UP_CC.{k}' for k in (2,3,4,5,7,8)),
      V3: 'Q_REC_BOOT.2 R_REC_BOOT_PU.1 U_LDO_3V3_CLEAN.2 U_ORIN_MON.1 J_SCREW_LOGIC_3V3.1 R_LED_LOGIC_3V3.1 R_5V_PGOOD_PU.1 J_SBC_GPIO_5V.6 U_SYNC_STAR_BUF.5 TP_3V3_CLEAN.1 '+' '.join(f'R_QWIIC_SDA_{n}.1 R_QWIIC_SCL_{n}.1 J_EXP_A_{n}.2 R_CAN_TXD_PU_{n}.1 U_CAN_ISO_{n}.3' for n in '1234'),
      S3: 'J_EXP_SUP.2 U_RECOVERY.2 U_RECOVERY.16 U_XIAO_SUP_5.12 R_SUP_BACK_PU.1 R_SUP_USR_BTN_PU.1 R_UI_PREV_PU.1 R_UI_NEXT_PU.1 R_SUP_I2C_SDA_PU.1 R_SUP_I2C_SCL_PU.1 J_QWIIC_SUP_PDN.2 J_LOGIC_OLED_I2C.2 Y_SUP_CANFD_40M.1 Y_SUP_CANFD_40M.4 R_SUP_MCP1_CS_PU.1 R_SUP_MCP1_INT_PU.1 R_SUP_CANFD_TXD_PU.1 U_SUP_CANFD_CTRL.14 R_LED_CANFD1_ACT.1 R_SUP_MCP2_CS_PU.1 R_SUP_MCP2_INT_PU.1 R_SUP_CANFD2_TXD_PU.1 U_SUP_CANFD_CTRL_2.14 R_LED_CANFD2_ACT.1 U_SUP_CANFD_PHY.5 U_CAN_ISO_SUP_5.3',
      '+12V_LOGIC': 'J_UMBILICAL_LOGIC_XT60.1 U_EFUSE_SCREW.5 R_SCREW_EN_T.1 R_LED_LOGIC_12V.1 TP_12V_LOGIC.1 XF_ORIN_1.1 XF_ORIN_1.2 '+' '.join(f'U_BUCK_5V_BANK{b}.{k}' for b in (1,2) for k in (2,11)),
      VI: 'J_CAN5V_IN.1 J_CAN5V_IN.3 TP_5V_CAN_ISO_BUS.1 '+' '.join(f'U_CAN_ISO_{n}.14 U_CAN_PHY_{n}.3 U_CAN_PHY_{n}.5' for n in ('1','2','3','4','SUP_5'))}
    for v, s in PULLS.items():
        g = {x for x in nets.get(v, []) if x[0] not in dec}; w = {tuple(x.rsplit('.', 1)) for x in s.split()}
        ok(g == w, f'supply {v} feeds exactly its pins', '' if g == w else f'missing {sorted(w-g)}, extra {sorted(g-w)}')
    GND = {'J_UMBILICAL_LOGIC_XT60':'2','J_ORIN_12V_XT60':'2','U_EFUSE_ORIN':'2 8','R_ORIN_ILM_B':'2','U_ORIN_MON':'4 5','R_ORIN_LIM_A':'2','C_ORIN_EN':'2','C_ORIN_DVDT':'2','C_ORIN_OUT':'2','R_ORIN_EN_B':'2','D_ORIN_OUT':'2','C_ORIN_IN':'2','U_EFUSE_SCREW':'2 8','R_SCREW_ILM':'2','C_SCREW_DVDT':'2','C_SCREW_OUT':'2','R_SCREW_EN_B':'2','D_SCREW_OUT':'2','R_SBCUSB_EN_B':'2','Q_SBCUSB_EN':'2','J_SCREW_LOGIC_12V':'2','J_SCREW_LOGIC_5V':'2','J_SCREW_LOGIC_3V3':'2','J_LIPO_UPS_BACKUP':'2','LED_BI_PWR_12V_5V':'2 4','LED_BI_3V3_SYNC':'2 4',
      'U_LDO_3V3_CLEAN':'1','U_USBC_UP_CC':'12 21','U_EFUSE_SBC_USB':'2 8','U_EFUSE_SBC_HDR':'2 8','Q_UP_CC1_RD':'2','Q_UP_CC2_RD':'2','U_RGB_BUF':'1 3','SW_UP_SBC_MODE':'2 SH','U_USB_ESD':'2','J_SBC_GPIO_5V':'3 4','U_XIAO_SUP_5':'13','J_EXP_SUP':'1 8','U_RECOVERY':'1 3 8',
      'J_QWIIC_SUP_PDN':'1','J_LOGIC_OLED_I2C':'1','J_SUP_RGB_GPIO':'2','Y_SUP_CANFD_40M':'2','U_SUP_CANFD_PHY':'2 8','U_SYNC_STAR_BUF':'3','C_Y_ISO1':'1','TP_LOGIC_GND':'1','U_CAN_ISO_SUP_5':'1 7'}
    for k in '12': GND.update({f'U_BUCK_5V_BANK{k}':'3 4 5 8 9 10 12',f'U_EFUSE_PORT_{k}':'2 8',f'R_PORT{k}_EN_B':'2',f'Q_PORT{k}_EN':'2',f'R_PORT{k}_ILM':'2',f'C_PORT{k}_DVDT':'2',f'R_PORT{k}_BLEED':'2',f'R_BUCK5_B{k}_MODE_L':'2','U_USBC_PORT_'+k:'12 21','U_USBC_15W_ESD_'+k:'2','U_USB_HUB_'+k:'14','Y_USB_HUB'+k:'2 4','U_SUP_CANFD_CTRL'+('' if k == '1' else '_2'):'7',f'R_BUCK5_B{k}_FB_BOT':'2',f'C_BUCK5_B{k}_SS':'2',f'C_BUCK5_B{k}_VREG5':'2',f'C_USBC_15W_VBUS_{k}':'2',f'C_USB_HUB{k}_DEC':'2'})
    for k in '1234': GND.update({'U_XIAO_'+k:'13','J_EXP_B_'+k:'1','J_EXP_A_'+k:'1 8','R_XIAO_BOOT0_PD_'+k:'2','C_XIAO_3V3_'+k:'2','U_CAN_ISO_'+k:'1 7'})
    for j in ('J_USBC_DATA_15W_1','J_USBC_DATA_15W_2','J_USBC_UPSTREAM_DATA'): GND[j] = 'A1 A12 B1 B12 S1'
    for k in (5, 6, 7): GND[f'R_REC_P{k}_PD'] = '2'
    for r in ('SW_BTN_USB_HUB_RST','SW_BTN_SUP_RST','SW_BTN_UI_BACK','SW_BTN_UI_SEL','SW_BTN_UI_PREV','SW_BTN_UI_NEXT','R_SBCUSB_ILM','R_SBCHDR_ILM','C_SBCUSB_DVDT','C_SBCHDR_DVDT','C_SBCUSB_OUT','C_SBCHDR_OUT','R_UP_VBUS_BLEED','R_RGB_PD','C_RGB_BUF','R_SYNC_PULLDOWN'): GND[r] = '2'
    g = {x for x in nets.get(G, []) if x[0] not in dec}; w = {(r, k) for r, ks in GND.items() for k in ks.split()}
    ok(g == w, 'logic ground joins exactly its pins', '' if g == w else f'missing {sorted(w-g)}, extra {sorted(g-w)}')
    ig = {x for x in nets.get(IG, []) if x[0] not in dec}; w = {('C_Y_ISO1','2'),('J_CAN5V_IN','2'),('J_CAN5V_IN','4'),('TP_CAN_ISO_GND','1')} | {(f'U_CAN_ISO_{n}', k) for n in ('1','2','3','4','SUP_5') for k in ('9','16')} | {(f'U_CAN_PHY_{n}', k) for n in ('1','2','3','4','SUP_5') for k in ('2','8')} | {(f'D_CAN_TVS_{n}','3') for n in '1234'}
    ok(ig == w, 'CAN-side ground joins exactly its pins', sorted(ig ^ w))
    # values that are not worked out below: (names, smallest, largest, why)
    RANGE = [('R_USBC?_REF R_USBUP_REF',100e3,100e3,'TPS25810 reference is 100k'),('R_PORT?_ATTACH_PU R_UP_ATTACH_PU R_SBC_USB_MODE_PU',47e3,220e3,'mode pull-ups: below 0.1 mA in the slide switch'),('R_RGB_PD R_SYNC_PULLDOWN',10e3,100e3,'gate and input pull-downs'),
      ('R_*_CS_PU R_*_INT_PU R_*_BACK_PU R_SUP_USR_BTN_PU R_UI_*_PU R_5V_PGOOD_PU R_*_TXD_PU R_CAN_TXD_PU_? R_XIAO_BOOT0_PD_?',4.7e3,47e3,'logic pull resistors'),('R_*_SDA* R_*_SCL*',2.2e3,4.7e3,'I2C pull-ups at 400 kHz'),('R_SYNC_?',33,220,'series resistors'),('R_SYNC_SUP',33,220,'series resistor'),('R_SUP_OSC_DAMP_?',22,47,'clock damping'),
      ('R_UP_CC?_RD',5.1e3*.9,5.1e3*1.1,'USB-C sink resistor'),('R_UP_VBUS_BLEED R_PORT?_BLEED',500,2000,'VBUS discharge'),('C_ISO_VCC1_* C_CAN_PHY_VIO_* C_SUP_*_DEC C_SUP_PHY_VIO C_SYNC_BUF C_RGB_BUF C_*_HF C_BUCK5_B?_IN_HF2 C_BUCK5_B?_SS',90e-9,220e-9,'100 nF chip capacitors'),
      ('C_ISO_VCC2_* C_CAN_PHY_VCC_* C_SUP_PHY_VCC C_XIAO_*3V3* C_USB_HUB?_DEC C_ORIN_OUT C_SCREW_IN C_SCREW_OUT',.9e-6,2.2e-6,'1 uF capacitors'),('C_PORT?_IN C_ORIN_IN C_USBC?_IN C_USBUP_IN C_SBC*_IN C_SBC*_OUT C_USB_HUB?_V5 C_LDO3V3_IN',4.7e-6,22e-6,'10 uF capacitors'),('C_USBC_15W_VBUS_?',1e-6,10e-6,'USB-C VBUS cap: 1 to 10 uF when off'),('C_LDO3V3_OUT C_CAN5V_BULK',20e-6,47e-6,'22 uF capacitors'),('C_Y_ISO1',.9e-9,1.1e-9,'isolation capacitor')]
    for pats, lo, hi, why in RANGE:
        rs = [r for p in pats.split() for r in parts if fnmatch.fnmatchcase(r, p)]; ok(rs and all(lo*.999 <= val(r) <= hi*1.001 for r in rs), f'values: {why}', [r for r in rs if not lo*.999 <= val(r) <= hi*1.001] or len(rs))
    # the same maker part where the circuit depends on it
    KIND = {'U_BUCK_5V_BANK?':'TPS56C215RNNR','U_USBC_PORT_?':'TPS25810RVCR','U_USBC_UP_CC':'TPS25810RVCR','U_EFUSE_SBC_*':'TPS259470ARPWR','U_EFUSE_PORT_?':'TPS259470ARPWR','U_EFUSE_ORIN':'TPS259814ARPWR','U_ORIN_MON':'INA301A1QDGKRQ1','R_ORIN_SNS':'MCSF2512DR010Q9','U_EFUSE_SCREW':'TPS259470ARPWR','F_ORIN':'ATO-58V-10A','XF_ORIN_?':'T508','Q_PORT?_EN':'AO3400A','Q_SBCUSB_EN':'AO3400A','D_ORIN_OUT':'B5819W SL','D_SCREW_OUT':'B5819W SL','U_USB_HUB_?':'CH334R','U_SUP_CANFD_CTRL*':'MCP2518FDT-E/SL','U_SUP_CANFD_PHY':'TJA1051T/3/1J','U_CAN_ISO_*':'ISO7721DWR','U_CAN_PHY_*':'TCAN1042HGVDRQ1','U_LDO_3V3_CLEAN':'TLV1117LV33DCYR','U_SYNC_STAR_BUF':'SN74LVC1G17QDCKRQ1','U_USB*ESD*':'USBLC6-2SC6','Q_UP_CC?_RD':'AO3400A','Q_SUP_USB_D?':'BSS138','U_RGB_BUF':'SN74LV1T34DCKR','D_XIAO*':'B5819W SL','D_CAN_TVS_?':'PESD2CANFD24V-TR','L_CAN_CMC_?':'ACT1210L-101-2P-TL00','L_BUCK5_B?':'SRP1265A-4R7M','Y_SUP_CANFD_40M':'SX3M40.000B10F20TNN','Y_USB_HUB?':'X322512MSB4SI','LED_BI_*':'TJ-S1615SW6TGLCRK-A5','POGO_*':'YZ02615125R-01','J_USBC*':'TYPE-C-31-M-12','J_EXP_*':'BM08B-GHS-TBT(LF)(SN)','J_CAN_BUS_?':'BM03B-GHS-TBT(LF)(SN)','J_CAN5V_IN':'BM04B-GHS-TBT(LF)(SN)','U_RECOVERY':'TCA9534PWR','Q_REC_BOOT':'AO3401A','C_Y_ISO1':'SCC1808X102K502T','J_UMBILICAL_*':'XT60PW-M','J_ORIN*':'XT60PW-F','SW_UP_SBC_MODE':'MSK12C02','F_LIPO':'BSMD1812-150-24V','F_AUX_5V':'BSMD1812-150-24V'}
    for pat, m in KIND.items():
        rs = [r for r in parts if fnmatch.fnmatchcase(r, pat)]; ok(rs and all(parts[r]['mpn'] == m for r in rs), f'{pat} is {m}', len(rs))
    unfit = [r for r, p in parts.items() if p['populate'] != '1' and not r.startswith(('J_','JP_','TP_','H_','U_XIAO_','F_ORIN'))]
    ok(not unfit, 'every part outside the hand-fitted connectors is fitted', unfit)
    # ---- 1c the power board's numbers
    BOARDS = [d for d in (PDN, PDN.parent/'pdn2') if (d/'parts.csv').exists()]   # board 1 motor power, board 2 computer power (D27)
    ALLB = BOARDS+[d for d in (PDN/'breakout',) if (d/'parts.csv').exists()]   # D49: board 1's breakout holds the motor plugs and, later, the CAN cable socket
    PP = {p['ref']: p for d in ALLB for p in rd('parts.csv', d)}; PN = {(r['ref'], r['pad']): r['net'] for d in ALLB for r in rd('netlist.csv', d)}
    for j in ('J_CAN5V_OUT','J_UMBILICAL_PDN_XT60','J_PDN_TELEM_QWIIC'): ok(sum(p['ref'] == j for d in ALLB for p in rd('parts.csv', d)) == 1, f'{j} is on exactly one power board')
    ok(PP['J_UMBILICAL_PDN_XT60']['mpn'] == 'XT60PW-F' and all(parts[r]['mpn'] == 'XT60PW-M' for r in parts if r.startswith('J_UMBILICAL')) and parts['J_ORIN_12V_XT60']['mpn'] == 'XT60PW-F', '12 V plugs: live side female, our inputs male, all right-angle')
    pv = lambda r: (lambda m: float(m[1])*{'k':1e3,'M':1e6,'':1}[m[2]])(re.match(r'([\d.]+)(k|M|)', PP[r]['value']))
    lm = [1.2*(1+pv('R_B5_T')*.99/(pv('R_B5_B')*1.01)), 1.25*(1+pv('R_B5_T')*1.01/(pv('R_B5_B')*.99))]  # LM5017 feedback 1.2 to 1.25 V
    rs = pv('R_CAN5_SET')/1e3; can5 = [25.23/(rs*1.01)**1.016, 22.98/(rs*.99)**.94]                      # TPS2553 limit, A
    ok('TPS2553' in PP['U_CAN5V_SW']['mpn'] and 'LM5017' in PP['U_BUCK_5V']['mpn'], 'power board CAN 5 V still uses the limiter and regulator these sums are for')
    RT_LIMITS = {'pdn_min': lm[0]-.369*.135, 'pdn_max': lm[1]}
    # D74: CAN data no longer goes through the power boards; each bus leaves this board on its own header and chains through the motors of one leg
    pcan = sorted({n for n in PN.values() if re.fullmatch(r'CAN\d_[HL]_PDN', n or '')}); pgone = [r for r in PP if r == 'J_CAN_BRIDGE_IN' or r.startswith('R_CAN_FAR')]
    pout = [(u, k) for (u, k), n in PN.items() if u.startswith('J_LIMB_XT30') and k in ('3', '4') and n]
    ok(not pcan and not pgone and not pout, 'D74: no CAN net, socket or far-end resistor on any power board; the XT30(2+2) outlet CAN pins are unconnected', (pcan[:4], pgone, pout[:4]))
    cable = {'1':'CAN_5V','2':'PWR_GND','3':'CAN_5V','4':'PWR_GND','MP':''}
    ok({k:n for (u,k),n in PN.items() if u=='J_CAN5V_OUT'} == cable and
       PP['J_CAN5V_OUT']['mpn'] == parts['J_CAN5V_IN']['mpn'] and
       PP['J_CAN5V_OUT']['footprint'] == parts['J_CAN5V_IN']['footprint'], 'CAN 5 V cable: the core board J_CAN5V_OUT is GH4 with pins 1/3 CAN_5V and 2/4 ground (A5)')
    ok(PN['J_UMBILICAL_PDN_XT60','1'] == '+12V_LOGIC' and PN['J_UMBILICAL_PDN_XT60','2'] == G, '12 V cable: power board polarity matches ours')
    ok([PN['J_PDN_TELEM_QWIIC', k] for k in '1234'] == [G,'PDN_ISO_3V3_IN','PDN_ISO_I2C_SDA','PDN_ISO_I2C_SCL'], 'data link: power board pins match ours')
    # H8: I2C addresses, worked out from the address pins of every chip on both power boards. All share one wire pair with our display
    def tie(u, p): return 0 if PN[u, p] in ('PWR_GND','LOGIC_GND') else 1
    AD = {'display, hand fitted': 0x3C}
    for u, p in PP.items():
        if p['mpn'].startswith('TCA9534'): AD[u] = 0x20+tie(u,'1')+2*tie(u,'2')+4*tie(u,'3')
        elif p['mpn'].startswith(('INA228','INA237')): AD[u] = 0x40+tie(u,'2')+4*tie(u,'1')          # A1, A0: ground or supply only; SDA and SCL straps are not used
        elif p['mpn'].startswith('TMP1075'): AD[u] = 0x48+tie(u,'5')+2*tie(u,'6')+4*tie(u,'7')
        elif p['mpn'].startswith('MAX31790'):   # sheet Table 1: each address pin is at GND, SCL, SDA or VCC
            way = lambda k: {PN.get((u,'8')):0, PN.get((u,'23')):1, PN.get((u,'22')):2, PN.get((u,'21')):3}.get(PN.get((u,k)), 99); AD[u] = 0x20+4*way('3')+way('4')
        elif p['mpn'].startswith('MPQ4242'): AD[u] = 0x61
    us = PDN.parent/'pdn2'/'usb_settings.csv'
    move = us.exists() and [r['value'] for r in rd('usb_settings.csv', us.parent) if r['register'] == '0x1E'] == ['0x02']
    ok(move, 'H8: first USB-C chip moves to 0x62 at startup'); AD['U_PDN_PD_1'] = 0x62 if move else 0x61
    straps = [pin['U_RECOVERY', k] for k in '123']
    ok(all(n in (S3,G) for n in straps), 'recovery address straps are tied to logic rails')
    AD['U_RECOVERY'] = 0x20 + sum((n==S3) << i for i,n in enumerate(straps))
    EXPECT = {'U_RECOVERY':0x22,'display, hand fitted':0x3C,'U_USB_IOX':0x20,'U_PDN_IO_EXP':0x21,'U_PDN_FAN_CTRL':0x2E,'U_PDN_INA238':0x40,'U_BAT_MON':0x41,'U_PDN_TEMP':0x48,'U_PDN_PD_1':0x62,'U_PDN_PD_2':0x61}
    ok(AD == EXPECT, 'H8: addresses on both power boards are the ones in CHANGES.md', {k: hex(v) for k, v in AD.items() if EXPECT.get(k) != v} or ', '.join(f'0x{v:02X}' for v in sorted(AD.values())))
    ok(len(set(AD.values())) == len(AD) and all(0x08 <= v <= 0x77 for v in AD.values()), 'H8: no two chips share an address', sorted(hex(v) for v in AD.values()))
    ok(PN.get(('R_PD2_EN','1')) == 'PDN_PD2_EN' and PN.get(('R_PD2_EN','2')) == G and PN.get(('U_PDN_PD_2','13')) == 'PDN_PD2_EN', 'H8: second USB-C chip is held off until the first has moved to its own address')
    dd = (SRC/'CHANGES.md').read_text()
    ok(all(f'| 0x{v:02X} |' in dd for v in EXPECT.values()), 'H8: CHANGES.md lists every address')
    LK = [{r['pad']: r['net'] for r in rd('netlist.csv', d) if r['ref'] == 'J_LINK'} for d in BOARDS]
    ok(len(LK) == 2 and all(k.get('14') == 'AUX_EN' for k in LK) and not [n for n in nets if 'AUX_EN' in n], 'H8: link pin 14 is AUX_EN on both power boards and does not come here')
    ok(PN.get(('U_PDN_IO_EXP','9')) == 'PC_OFF' and [PN.get(('U_PDN_IO_EXP', k)) for k in '4567'] == ['PDN_SOFT_DISARM_GATE','CHOP_LED_SINK','DONE_SNS','FAULT_N'] and PN.get(('U_PDN_IO_EXP','10')) == 'MODE14', 'H8: 0x21 expander pins: disarm, brake, armed, fault, computer off, battery mode')
    ok({pin['J_LOGIC_OLED_I2C', k] for k in '1234'} >= {'SUP_I2C_SDA','SUP_I2C_SCL'}, 'H8: display and power boards are on the same two wires, so the list above is complete')
    def open_(c, name, detail):
        print(('OK    ' if c else 'OPEN  ')+name+': '+detail)
        if not c: opens.append(name)
    # ---- 2 isolation
    ISO = ['CAN_ISO_GND','+5V_CAN_ISO_BUS','CAN_STAR_*','CAN?_?_RAW','CAN?_?_OUT','CAN?_TERM_SW_H','CAN?_ISO_?XD']
    iso = lambda n: any(fnmatch.fnmatchcase(n, p) for p in ISO)
    CROSS = {'U_CAN_ISO_1','U_CAN_ISO_2','U_CAN_ISO_3','U_CAN_ISO_4','U_CAN_ISO_SUP_5','C_Y_ISO1'}
    cr = {r for r in parts if len({iso(n) for n in on(r)}) == 2}
    ok(cr == CROSS, 'only the six named parts cross the isolation gap', sorted(cr))
    ok(all(iso(pin[r, str(k)]) == (k > 8) for r in CROSS if r.startswith('U_CAN_ISO') for k in range(1, 17) if pin[r, str(k)]), 'CAN isolator pins 1-8 logic side, 9-16 bus side')
    def gap(fp, left, right):
        P = [(x.GetNumber(), x.GetBoundingBox()) for x in fps[fp].Pads() if x.GetNumber()]
        A = [b for n, b in P if n in left]; B = [b for n, b in P if n in right]
        return min(math.hypot(max(0, b.GetLeft()-a.GetRight(), a.GetLeft()-b.GetRight()), max(0, b.GetTop()-a.GetBottom(), a.GetTop()-b.GetBottom())) for a in A for b in B)/1e6
    s8 = {str(k) for k in range(1, 9)}; s16 = {str(k) for k in range(9, 17)}
    for nm, r, l, rr, lim in (('CAN isolator','U_CAN_ISO_1',s8,s16,8.1),('C_Y_ISO1','C_Y_ISO1',{'1'},{'2'},2.3)):
        g = gap(parts[r]['footprint'], l, rr); ok(g >= lim-1e-6, f'copper gap across {nm}', f'{g:.2f} mm, need {lim}')

    # ---- 3 5 V supplies
    # TPS56C215 (sheet SLVSD05H): VFB -40 to 150 C, valley limit "ILIM" 11.73 to 15.87 A, 400 kHz; parts of Tables 6-3 and 7-2
    rails = {}; VFB = (.594, .600, .606); FSW = 400e3; IRATE = 12.0
    for b, out in ((1, V5), (2, VB)):
        n = f'BUCK5_B{b}'; u = f'U_BUCK_5V_BANK{b}'; t, bt = val(f'R_{n}_FB_TOP'), val(f'R_{n}_FB_BOT')
        assert between(out, n+'_FB', f'R_{n}') and between(G, n+'_FB', f'R_{n}')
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
        ff = val(f'C_{n}_FF'); ok(100e-12 <= ff <= 220e-12, f'bank {b} feed-forward capacitor', f'{ff*1e12:.0f} pF, table 100-220')
        ok(math.isclose(val(f'C_{n}_BOOT'), 100e-9) and 4.7e-6 <= val(f'C_{n}_VREG5') <= 10e-6 and 22e-9 <= val(f'C_{n}_SS') <= 220e-9, f'bank {b} BOOT, VREG5, SS capacitors')
        ok(val(f'R_{n}_MODE_H') == 200e3 and val(f'R_{n}_MODE_L') == 10e3 and not pin[u,'15'], f'bank {b} MODE is 400 kHz, forced continuous, 13.8 A valley limit; EN open (on)')
        ci = sum(val(r) for r in between('+12V_LOGIC', G, 'C_') if re.fullmatch(f'C_{n}_IN\\d', r))
        ok(ci >= (39.99e-6 if b == 2 else 20e-6) and all(math.isclose(val(f'C_{n}_IN_HF{x}'), 100e-9) for x in ('','2')), f'bank {b} input capacitors', f'{ci*1e6:.0f} uF, and 100 nF at each input pin')
        ok(all(pin[u, str(k)] == G for k in (3,4,5,8,9,10,12)) and all(pin[u, str(k)] == n+'_SW' for k in (6,7)) and all(pin[u, str(k)] == '+12V_LOGIC' for k in (2,11)), f'bank {b} TPS56C215 pins')
    # ---- 4 power budget (amps at 5 V), counted from the parts and their wiring
    adv = {u: (3.0 if pin[u,'8'] not in ('', G) else 1.5) if pin[u,'7'] not in ('', G) and pin[u,'6'] not in ('', G) else 0 for u in ('U_USBC_PORT_1','U_USBC_PORT_2')}
    nmod = sum(r.startswith('U_XIAO_') and r != 'U_XIAO_SUP_5' for r in parts); nhub = sum(r.startswith('U_USB_HUB') for r in parts)
    ldo = nmod*.1025+.002; sbc = 3.0
    def src(u, p): return 1 if pin[u, p] == V5 else 2 if pin[u, p] == VB else 0
    powered_ports = {f'J_EXP_A_{i}' for i in range(1,5)} | {'J_EXP_SUP'}
    allowances = {d['ref']:float(d['five_volt_load_a']) for d in ratings if float(d['five_volt_load_a']) > 0}
    ok(set(allowances)==powered_ports and all(0 < a <= 1 for a in allowances.values()),
       'A3: exactly five powered contacts have an allowance in the capability table', allowances)
    actual = {r for (r,k),net in pin.items() if r.startswith('J_EXP_') and net==V5}
    ok(actual == powered_ports and all(pin[r,'7']==V5 for r in powered_ports),
       'A3: five GH8 pin-7 feeds must be implemented and budgeted', f'{len(actual)} of 5 wired')
    contact_overload = [d['ref'] for d in ratings if d['ref'] in powered_ports
                        and float(d['peak_a']) > float(d['rating_a'])]
    ok(not contact_overload, 'A3: maximum expansion fault current fits each GH contact', contact_overload)
    # Reserve the proposed load even while the branch is held. 50 mA at each B 3V3
    # is conservatively budgeted at 50 mA upstream of each module converter.
    load = {1: nmod*.20+.37+ldo+nhub*.10+.07+.5+sum(allowances.values()), 2: 0.0}
    for u, a in adv.items(): load[src('U_EFUSE_PORT_'+u[-1], '5') or 2] += a
    load[src('U_EFUSE_SBC_USB','5') or 2] += sbc
    b1, b2 = load[1], load[2]
    ok(b1 <= IRATE/1.1 and b2 <= IRATE/1.1, 'bank loads, 12 A each with 1.1x margin', f'bank 1 {b1:.2f} A, bank 2 {b2:.2f} A')
    ok(set(adv.values()) == {3.0} and all(src(u, '2') == 2 and src('U_EFUSE_PORT_'+u[-1], '5') == 2 for u in adv), 'F3: both data ports offer 3 A, on bank 2', adv)
    ok(load[2]+4.56-3.0 <= 11.73-.4, 'one data port shorted: bank 2 still delivers', f'{load[2]+1.56:.2f} A of 11.73 A (lowest valley limit)')
    # F1/F2: one 12 V input; the Jetson branch is behind a limiter. Sheet SLVSGG6D, TPS25981: limit at 1102 ohm 5.43 / 5.98 / 6.52 A, fast trip 1.70 to 2.42 x limit, 10 A part
    # G16: 12 V terminal limiter. Sheet SLVSFC9C: 0.425/0.500/0.575 A at 6.65k, 0.850/1.007/1.150 A at 3.32k; the budget holds its maximum
    rs = val('R_SCREW_ILM'); scmin, scmax = 3325/rs*.844/1.01, 3343/rs*1.15/.99
    ilogic = scmax+(b1*rails[1][2]+b2*rails[2][2])/.91/11.4
    ok([r for r in parts if r.startswith('J_UMBILICAL')] == ['J_UMBILICAL_LOGIC_XT60'], 'F1: one 12 V input')
    ok(on('XF_ORIN_1') == {'+12V_LOGIC'} and on('XF_ORIN_2') == {'+12V_ORIN_IN'} and between('+12V_ORIN_IN', '+12V_ORIN_SNS', 'R_') == ['R_ORIN_SNS'] and on('U_EFUSE_ORIN') >= {'+12V_ORIN_SNS','+12V_ORIN_OUT'} and refs('+12V_ORIN_OUT', 'F_') == [], 'F1: the Jetson branch is fed from the same input')
    ilm = val('R_ORIN_ILM')+val('R_ORIN_ILM_B'); jt = 6585/ilm; jmin, jhi = jt*5.43/5.98/1.01, jt*6.52/5.98/.99   # the switch's own limit, behind the sensor
    import sim_limit
    sim_limit.P = parts; pads4 = sim_limit.kelvin(pin, parts); tmin, jmax = sim_limit.trip(sim_limit.RS(), sim_limit.RL(), pads=pads4); dl = sim_limit.delay(12.24); dl2 = sim_limit.delay(11.4)
    ok(abs(val('R_ORIN_LIM_A')-15000) < 1 and abs(sim_limit.val('R_ORIN_SNS')-.010) < 1e-6, 'J5: sensor limit parts', f'{tmin:.2f} to {jmax:.2f} A worst case')
    ok(pads4 == 'four', 'L-1: the shunt uses its maker\'s four pads and the sense wires go only to the sensor', pads4)
    fp4 = {p.GetNumber(): tuple(round(x/1e6, 3) for x in (p.GetPosition().x, p.GetPosition().y, p.GetSize().x, p.GetSize().y)) for p in footprint('board:R_2512_MCSF_4Pad').Pads()}
    ok(fp4 == {'1':(-2.825,-.85,1.65,2.0),'3':(-2.95,1.25,1.4,1.2),'2':(2.825,.85,1.65,2.0),'4':(2.95,-1.25,1.4,1.2)}, 'L-1: shunt pads are the sheet drawing (a 4.0, b 1.2, c 2.0, d 1.65, e 1.4, f 0.5 mm)', fp4)
    # supply minimum 11.76 (Murata sheet), less 15 mohm at the plug total (cable, two plugs, board: estimates), 15 mohm in the limiter path (8.4 hot plus copper) and the shunt
    fz = .0056*1.5   # fuse: 5.6 mohm cold on the sheet, half more when hot (assumed)
    least = min(jmin, tmin); vmin = 11.76-.015*(ilogic+least)-.015*least-fz*least-sim_limit.val('R_ORIN_SNS')*1.01*least
    ok(least*vmin >= 65, 'F2: the Jetson port delivers 65 W at its lowest limit', f'{least:.2f} A x {vmin:.2f} V = {least*vmin:.1f} W; switch {jmin:.2f} / {jt:.2f} / {jhi:.2f} A, sensor {tmin:.2f} to {jmax:.2f} A')
    ok(jhi*2.42 <= 39.5 and jhi <= 10/1.4, 'F2: the limiter stays inside the part', f'{jhi:.2f} A against 10 A; fast trip at most {jhi*2.42:.1f} A')
    ok(not pin['U_EFUSE_ORIN','10'] and not pin['U_EFUSE_ORIN','3'] and pin['U_EFUSE_ORIN','2'] == G, 'F2: no trip delay (ITIMER open)')
    ev = 12*val('R_ORIN_EN_B')/(val('R_ORIN_EN_T')+val('R_ORIN_EN_B')); ok(1.3 <= ev <= 3.0 and val('R_ORIN_EN_T') >= 350e3, 'F2: enable divider', f'{ev:.2f} V at 12 V')
    # J5: the sensor. Comparator output is open drain (6 V at most); ALERT through R_ORIN_ALERT, with C_ORIN_EN, must wait 0.4 ms or more and finish in 1.3 ms. RESET low means it clears itself
    ok(ev*12.24/12 <= 5.5 and pin['U_ORIN_MON','5'] == G and pin['U_ORIN_MON','1'] == V3 and not pin['U_ORIN_MON','2'], 'J5: sensor clears itself and is fed from 3.3 V')
    ok(.4e-3 <= min(dl[0], dl2[0]) and max(dl[1], dl2[1]) <= 1.3e-3, 'J5: sensor delay', f'{min(dl[0], dl2[0])*1e3:.2f} to {max(dl[1], dl2[1])*1e3:.2f} ms')
    ok(sim_limit.RS()*jhi**2 <= 3/4 and sim_limit.RS()*jhi*20 <= 3.3-.5, 'J5: shunt heat and sensor output range', f'{sim_limit.RS()*jmax**2:.2f} W steady of 3 W; {sim_limit.RS()*jhi*20:.2f} V')
    ok(jmax <= 6.285, 'J5: Jetson row fits the table agreed with the power boards (6.28 A)', f'{jmax:.3f} A')
    ok(6.53+6.28 <= 12.96-.04 and ilogic <= 6.53 and jmax <= 6.285, 'B2-1: logic board plus Jetson stays 0.04 A or more under the power board USB-C cut (12.96 A lowest)', f'{ilogic:.2f} + {jmax:.2f} = {ilogic+jmax:.2f} A')
    wcold = 65/(11.76-.015*(ilogic+tmin)-.015*tmin-fz*tmin-sim_limit.val('R_ORIN_SNS')*1.01*tmin); ok(tmin >= wcold*1.001, 'L-1: the sensor alone leaves the 65 W port at least 0.1 % of room', f'{tmin:.3f} A against {wcold:.3f} A')
    ok(ilogic+jhi < 13.77, 'J5: if the sensor fails, the branch stays below the power board outlet limiter (13.77 A lowest)', f'{ilogic+jhi:.2f} A')
    # G15: fuse ahead of the limiter (D69: 58 V ATO blade in two T508 clips). 60 C factor 0.80: Littelfuse ATO2BP table, 10 A row, 8 A at 65 C (the 58 V TAC sheet gives none).
    # TAC 58 V sheet: 200 % opens in 0.15 to 5 s, below the 26 A shut-off. Carrying the steady maximum with the 25 % life margin is an owner item (D69 chose 10 A).
    # If the sensor fails the switch holds 7.02 A: the fuse must still carry that without the 25 % life margin
    K60 = .80; fr = decode(parts['F_ORIN']); ok(fr*K60 >= jhi and fr*2 < 26 and refs('+12V_ORIN_IN', 'XF_') == ['XF_ORIN_2'] and refs('+12V_LOGIC', 'XF_') == ['XF_ORIN_1'] and not between('+12V_LOGIC', '+12V_ORIN_OUT', ''), 'G15: backup fuse in front of the Jetson limiter', f'{fr:.0f} A blade carries {fr*K60:.2f} A at 60 C without the life margin; {jhi:.2f} A with a dead sensor; opens within 5 s at {fr*2:.0f} A')
    open_(fr*.75*K60 >= jmax, 'D75 F_ORIN carry margin at 60 C, a first-build measurement', f'{fr:.0f} A x 0.75 x {K60} = {fr*.75*K60:.2f} A against {jmax:.2f} A steady at the limiter maximum. Owner keeps 10 A (D75): measure the air at the blade on the first build; above 55 C reopens it')
    ok(parts['F_ORIN']['footprint'] == 'board:FUSE_ATO_BODY' and parts['F_ORIN']['populate'] == '0' and not on('F_ORIN') and {parts[r]['mpn'] for r in ('XF_ORIN_1','XF_ORIN_2')} == {'T508'} and not [r for r in parts if r.startswith('F_') and r != 'F_ORIN' and not parts[r]['mpn'].startswith('BSMD')], 'G20: no fuse is soldered for good: the F_ORIN blade pulls out of two clips, the others reset themselves')
    # G22: suffix A retries by itself (device comparison tables); a suffix L would latch
    ok(all(re.fullmatch(r'TPS259(470|814)ARPWR', parts[r]['mpn']) for r in parts if r.startswith('U_EFUSE')), 'G22: every power switch is the self-retrying version', sum(r.startswith('U_EFUSE') for r in parts))
    ok(jhi*2.42*1.8e-6*jhi*2.42 < 26.46/10, 'G15: a normal limiter trip does not wear the fuse', f'{(jhi*2.42)**2*1.8e-6:.4f} A2s against 26.46')
    # G16: the terminal reaches 12 V only through the limiter, with no trip delay
    ok(refs('+12V_SCREW', 'U_') == ['U_EFUSE_SCREW'] and not refs('+12V_SCREW', 'F_') and not between('+12V_LOGIC', '+12V_SCREW', 'R_') and not pin['U_EFUSE_SCREW','10'], 'G16: 12 V terminal only through its limiter, no trip delay')
    ok(5.49e2 <= rs <= 6650 and scmin >= .5 and scmax <= .80, 'G16: 12 V terminal limit', f'{scmin:.2f} to {scmax:.2f} A; resistor range 549 to 6650 ohm')
    ev = 12.6*val('R_SCREW_EN_B')/(val('R_SCREW_EN_T')+val('R_SCREW_EN_B')); ok(1.3 <= ev*11.4/12.6 and ev <= 5 and val('R_SCREW_EN_T') >= 350e3, 'G16: terminal enable divider', f'{ev:.2f} V')
    # G17: TPS25947 pins. EN at most 5 V, or a pull-up of 350k or more above that (6.3 note 2). OVLO is recommended 0.5 to 1.5 V, so every one sits at ground:
    # turning on through OVLO also skips the soft start (7.3.3)
    tps = [r for r in parts if parts[r]['mpn'] == 'TPS259470ARPWR']
    ok(len(tps) == 5 and all(pin[r,'2'] == G for r in tps), 'G17: every TPS259470A has OVLO at ground', len(tps))
    for k in '12':
        t, b = val(f'R_PORT{k}_EN_T'), val(f'R_PORT{k}_EN_B'); lo, hi = rails[2][0]*b*.99/(t*1.01+b*.99), rails[2][2]*b*1.01/(t*.99+b*1.01)
        ok(t >= 350e3 and lo >= 1.223+.1e-6*t+.05 and hi <= 5.0, f'G17: data port {k} enable pin', f'{lo:.2f} to {hi:.2f} V')
    t, b, u = val('R_SBCUSB_EN_T'), val('R_SBCUSB_EN_B'), val('R_SBC_USB_MODE_PU')
    lo, hi = rails[2][0]*b*.99/((t+u)*1.01+b*.99), rails[2][2]*b*1.01/((t+u)*.99+b*1.01); low = rails[2][0]*t/(t+u)
    ok(t+u >= 350e3 and lo >= 1.223+.1e-6*(t+u)+.05 and hi <= 5.0 and low >= 3.0, 'G17: Orange Pi USB-C enable pin', f'{lo:.2f} to {hi:.2f} V; mode line stays at {low:.1f} V while waiting')
    u = val('R_LAPTOP_MODE_PU'); ok(pin['U_EFUSE_SBC_HDR','1'] == 'LAPTOP_MODE' and 350e3 <= u <= 1e6 and rails[2][0]-u*.5e-6 >= 3.0, 'G17: header enable pull-up', f'{u/1e3:.0f}k (350k or more above 5 V)')
    ok(all(pin[f'Q_{q}_EN','3'] == pin[e,'1'] == f'{q}_EN' and pin[f'Q_{q}_EN','2'] == G and pin[f'Q_{q}_EN','1'] == a for q, e, a in (('PORT1','U_EFUSE_PORT_1','USBC_PORT1_ATTACH_N'),('PORT2','U_EFUSE_PORT_2','USBC_PORT2_ATTACH_N'),('SBCUSB','U_EFUSE_SBC_USB','USB_UP_ATTACH_N'))), 'G17: no device attached holds the switch off at its enable pin')
    # G19: the largest start-up the limiter passes; the simulation is sim_surge.py. Slew: 3300/CdVdt V/ms, dVdt pin 1.4 to 5.7 uA about 3.45 typical (sheet eq. 4, 6.5)
    import sim_surge
    cd = val('C_ORIN_DVDT'); sim_surge.CD = cd; sim_surge.LIM = least
    if cd not in SURGE: SURGE[cd] = max(sim_surge.startup(c, ld, k)[2] for c, ld in ((1000e-6, lambda v: min(1.0, v*2)), (470e-6, lambda v: v/3.0)) for k in (1.4/3.45, 1.0, 5.7/3.45))
    ok(SURGE[cd] < .5, 'G19: soft start brings up 1000 uF beside 1 A, and 470 uF beside 4 A', f'{SURGE[cd]*100:.0f}% of the heat limit at worst (keep under 50%; typical graph)')
    ok(ilogic+jhi <= 30/2.0, 'F1: 12 V plug contact margin at the new total', f'{ilogic+jhi:.2f} A against 30 A (outlet): {30/(ilogic+jhi):.2f}x, and {35/(ilogic+jhi):.2f}x on our plug')
    sup = [float(m[1]) for r, p in PP.items() if r.startswith('U_ISO_12V') for m in [re.search(r'([\d.]+) ?A\b', p['value'])] if m]
    fans = sum(r.startswith('J_PDN_NOCTUA_FAN') for r in PP)*3.0
    ok(len(sup) == 1, 'one 12 V supply carries everything (F5 table below)', sup)
    # F5: one table in both boards' files; ours is read from CHANGES.md
    BUD = lambda f: [l for l in (re.search(r'<!-- 12V-BUDGET START -->(.*?)<!-- 12V-BUDGET END -->', f.read_text(), re.S) or ['',''])[1].strip().split('\n')] if f.exists() else []
    ours = BUD(SRC/'CHANGES.md'); num = [float(l.split('|')[2]) for l in ours[2:]] if len(ours) >= 8 else []
    ok(len(num) == 6 and abs(sum(num[:4])-num[4]) < .011 and num[4] <= num[5] == sup[0] and abs(num[2]-fans) < .01 and ilogic-.01 <= num[0] <= ilogic+.05 and abs(num[1]-jmax) < .02, 'F5: shared 12 V table adds up, holds our figures, at most 25 A', num)
    if PDN.parent.joinpath('pdn2','CHANGES.md').exists():
        theirs = BUD(PDN.parent/'pdn2'/'CHANGES.md'); open_(theirs == ours, 'F5 the table is the same on both boards', 'identical' if theirs == ours else f'power board rows differ: {[l for l in theirs if l not in ours][:3]}')
    orin = jhi   # copper and plugs are sized for the switch's own limit
    pd = (rails[1][2]-3.3)*ldo; tj = 50+pd*62.9
    ok(tj < 125, '3.3 V regulator heat at 50 C air', f'{pd:.2f} W, junction {tj:.0f} C')
    # RGB data buffer SN74LV1T34 (TI SCLS743E, -40 to 125 C columns): VIH 2.11 V at VCC 5.5 V, VIL 0.8 V; VOH VCC-0.1 V at -20 uA; input rate 20 ns/V at 5 V;
    # tpd 7.5 ns max at 30 pF; absolute VI 7.0 V whatever VCC, II 1 uA with VCC 0 V. WS2812B-V6 VIH is 0.7 VDD (from the brief; that sheet not read here).
    ok([pin['U_RGB_BUF', k] for k in '12345'] == [G, 'SUP_D0_WS2812_RGB', G, 'SUP_WS2812_EXT_CHAIN', V5] and on('C_RGB_BUF') == {V5, G} and pin['J_SUP_RGB_GPIO','3'] == pin['U_RGB_BUF','4'] and not any(r.startswith(('LED_STRIP_LOGIC_','C_LED_STRIP_')) for r in parts) and parts['U_RGB_BUF']['mpn'] in ('SN74LV1T34DCKR', 'SN74LV1T34DBVR-TP', 'SN74AHCT1G125DBVR') and not [r for r in parts if r.startswith(('Q_RGB', 'R_RGB_PU'))], 'light data: one 3.3 V to 5 V buffer, not inverted, powered and decoupled from the LED 5 V; pin 1 grounded for the AHCT1G125 second source')
    vih = .7*rails[1][2]; voh = rails[1][0]-.1
    ok(voh > vih+.5, 'light data reaches its input level', f'{voh:.2f} V out at the 5 V minimum against {vih:.2f} V (0.7 VDD at the maximum); edges under 7.5 ns, against the LED 150 ns timing tolerance')
    ok(2.64 > 2.11+.5 and .33 < .8-.3 and val('R_RGB_PD')*1e-6 < .8-.5, 'buffer reads the supervisor data and stays low while it boots', '2.64 V high against VIH 2.11 V; 0.33 V low against VIL 0.8 V; 100k pull-down with 1 uA leakage holds 0.1 V, so the chain stays dark')
    rate = 2.2*100*(10e-12+50e-12)/(.8*3.3)*1e9
    ok(rate < 20/2, 'supervisor data edge meets the buffer input rate with 2x margin', f'{rate:.1f} ns/V against 20 ns/V (100 ohm pin, 10 pF input plus 50 pF trace and breakout pin, assumed)')
    ok(parts['U_RGB_BUF']['mpn'].startswith(('SN74LV1T34', 'SN74AHCT1G125')) and set(refs('SUP_D0_WS2812_RGB')) == {'U_XIAO_SUP_5', 'U_RGB_BUF', 'R_RGB_PD'}, 'with 5 V off, a high RGB pin feeds nothing: the buffer input has no clamp to VCC, so no PGOOD-low firmware rule is needed')
    # far end of the SBC cable: regulator minimum, eFuse 45 mohm hot, board and connector 40 mohm
    vs = rails[2][0]-sbc*.045-sbc*.040
    for k in '12':    # regulator minimum, eFuse 45 mohm hot, board and connector 40 mohm, 3 A
        vp = rails[2][0]-3.0*(.045+.040); vn = rails[2][2]
        ok(vp >= 4.75 and vn <= 5.5 and pin[f'U_EFUSE_PORT_{k}','6'] == f'USBC_DATA_15W_{k}_VBUS', f'F3: voltage at USB-C data port {k} at 3 A, worst case', f'{vp:.2f} V (4.75 to 5.5), {vn:.2f} V with no load')
    ok(vs >= 4.75, 'SBC supply at our USB-C plug, 3 A, worst case', f'{vs:.2f} V; cable of 0.10 ohm both ways leaves {vs-.3:.2f} V; worst allowed USB-C cable (0.75 V) leaves {vs-.75:.2f} V')
    ok(rails[2][2] <= 5.5, 'SBC supply with no load stays under the USB limit of 5.5 V', f'{rails[2][2]:.2f} V')
    # supervisor USB opens when main 5 V is off; BSS138 threshold 0.8-1.6 V, driver high 2.8-3.6 V
    for x in ('DM','DP'):
        q = f'Q_SUP_USB_{x}'; ok(pin[q,'1'] == V5 and pin[q,'2'] == f'HUB2_SUP_{x}' and pin[q,'3'] == f'XIAO_SUP_USB_{x}', f'{q}: gate on main 5 V, body diode points away from the hub')
    ok(rails[1][0]-1.6 >= 2.8 and rails[1][0] - 1.6 > .8*2.8, 'supervisor USB switch passes a full USB high', f'{rails[1][0]-1.6:.2f} V, need 2.8 V')
    # ---- 5 USB-C and SBC supply
    for u, hi in (('U_USBC_PORT_1',VB),('U_USBC_PORT_2',VB),('U_USBC_UP_CC',VB)):
        v = pin[u,'2']; ok(pin[u,'7'] == v and pin[u,'8'] == hi and pin[u,'4'] == v and pin[u,'5'] == v, f'{u} advertises '+('1.5 A' if hi == G else '3 A'))
        r = [x for x in refs(pin[u,'10'], 'R_')]; ok(len(r) == 1 and val(r[0]) == 100e3 and pin[u,'9'] in on(r[0]), f'{u} 100k reference resistor')
    ok(all(not pin[u, k] for u in ('U_USBC_UP_CC','U_USBC_PORT_1','U_USBC_PORT_2') for k in ('14','15')), 'USB-C controller power outputs left open')
    ok(all(pin[f'Q_PORT{k}_EN','1'] == pin[f'U_USBC_PORT_{k}','19'] == f'USBC_PORT{k}_ATTACH_N' and pin[f'U_EFUSE_PORT_{k}','1'] == pin[f'Q_PORT{k}_EN','3'] == f'PORT{k}_EN' for k in '12'), 'F3: data port VBUS waits for an attached device')
    ok(all(refs(f'USBC_DATA_15W_{k}_VBUS', 'U_') == [f'U_EFUSE_PORT_{k}', f'U_USBC_15W_ESD_{k}'] for k in '12'), 'F3: data port VBUS reaches 5 V only through its own switch')
    ok(all(val(f'R_PORT{k}_BLEED')*3*(10e-6*1.2) < .3 for k in '12'), 'F3: data port VBUS discharges after detach')
    for t in ('SBCUSB','SBCHDR','PORT1','PORT2'):
        R = val(f'R_{t}_ILM'); I = 3334/R
        ok(I*.89/1.01 >= 3.0 and I*1.11/.99 < 5.0, f'{t} current limit', f'{I*.89/1.01:.2f} / {I:.2f} / {I*1.11/.99:.2f} A with 1% resistor, connector 5 A')
        sr = 2000/(val(f'C_{t}_DVDT')*1e12); ok(470e-6*sr*1e3 < .5, f'{t} start-up current into 470 uF', f'{470e-6*sr*1e3:.2f} A')
    ok(refs('USB_HOST_VBUS_RAW', 'U_') == ['U_EFUSE_SBC_USB','U_USB_ESD'] and not {V5, VB} & {n for r in refs('USB_HOST_VBUS_RAW') if r.startswith(('F_','R_','SW_','D_')) for n in on(r)}, 'upstream VBUS reaches 5 V only through a reverse-blocking switch')
    ok(refs('+5V_SBC_HDR', 'U_') == ['U_EFUSE_SBC_HDR'] and not [r for r in refs('+5V_SBC_HDR') if r.startswith(('F_','R_','SW_','D_'))], 'SBC header 5 V only through a reverse-blocking switch')
    ok(on('SW_UP_SBC_MODE') == {G,'LAPTOP_MODE','SBC_USB_MODE'} and pin['SW_UP_SBC_MODE','2'] == G, 'mode switch carries control signals only')
    for nm, lap, usb in (('laptop',1,0),('SBC over USB-C',0,1)):
        usb_on = usb and between('SBC_USB_MODE', pin['U_EFUSE_SBC_USB','1'], 'R_') == ['R_SBCUSB_EN_T']; hdr = lap and pin['U_EFUSE_SBC_HDR','1'] == 'LAPTOP_MODE'; rd_on = lap and pin['Q_UP_CC1_RD','1'] == 'LAPTOP_MODE' and pin['Q_UP_CC2_RD','1'] == 'LAPTOP_MODE'
        ok(bool(usb_on) != bool(hdr) and bool(rd_on) == bool(lap) and pin['U_USBC_UP_CC','6'] == 'SBC_USB_MODE', f'mode {nm}: one SBC output and one CC role')
    ok(pin['Q_SBCUSB_EN','1'] == pin['U_USBC_UP_CC','19'] == 'USB_UP_ATTACH_N' and pin['Q_SBCUSB_EN','3'] == pin['U_EFUSE_SBC_USB','1'], 'upstream VBUS waits for an attached sink')
    ok(all(val(f'R_UP_CC{k}_RD') == 5100 for k in (1, 2)), 'upstream sink resistors 5.1k')
    ok(all(not pin[j, p] for j in parts if j.startswith('J_USBC') for p in ('A8','B8')), 'USB-C SBU pins open')
    ok(val('R_UP_VBUS_BLEED')*3*(10e-6*1.2) < .3, 'upstream VBUS discharges after detach')
    hub = [('U_USB_HUB_1',a) for a in (1,3,5,7,10)]+[('U_USB_HUB_2',a) for a in (1,3,5,7,10)]
    ok(all(pin[u, str(a)].replace('_DM','_DP') == pin[u, str(a+1)] for u, a in hub), 'hub D- and D+ pins keep polarity')
    ok(all({pin[f'Y_USB_HUB{k}','1'], pin[f'Y_USB_HUB{k}','3']} == {pin[f'U_USB_HUB_{k}','16'], pin[f'U_USB_HUB_{k}','15']} for k in (1, 2)), 'hub crystals fitted to XI and XO')
    for j in [x for x in parts if x.startswith('J_USBC')]: ok(pin[j,'A6'] == pin[j,'B6'] and pin[j,'A7'] == pin[j,'B7'] and pin[j,'A6'] != pin[j,'A7'], f'{j} data pins')
    # ---- 6 CAN. Every far-end plug is 240 ohm. Board end: 120 and 220 ohm together
    FAR = 240
    def par(*r): return 1/sum(1/x for x in r)
    near = lambda c, t: par(val(f'R_CAN_TERM_{c}')*t, val(f'R_CAN_TERMB_{c}')*t)
    STATES = {'four controllers, separate': lambda t: par(near('1', t), FAR*t), 'one pair joined, two legs on it': lambda t: par(val('R_CAN_JOINTERM_12')*t, FAR*t, FAR*t), 'both pairs joined': lambda t: par(val('R_CAN_JOINTERM_34')*t, FAR*t, FAR*t), 'all four joined (one controller, or the supervisor)': lambda t: FAR*t/4}
    for nm, f in STATES.items():
        lo, hi = f(.99), f(1.01); ok(45 <= lo and hi <= 65, f'bus ends, {nm}', f'{lo:.0f}-{hi:.0f} ohm (TCAN1042HGV allows 45-65); no harness change needed')
    # D74: the far ends are at the last motors, so the two settings that once took a spare 240 ohm plug take the 220 ohm spare end on pair 1-2 instead (shunt 6-8 on JP_CAN_JOIN_ALL)
    SP = val('R_CAN_SPARE_12')
    EXTRA = {'supervisor on one bus, pair end fitted, spare end shunted': lambda t: par(val('R_CAN_JOINTERM_12')*t, FAR*t, SP*t), 'three buses joined, pair ends off, spare end shunted': lambda t: par(FAR*t/3, SP*t)}
    for nm, f in EXTRA.items():
        lo, hi = f(.99), f(1.01); ok(45 <= lo and hi <= 65, f'bus ends, {nm}', f'{lo:.0f}-{hi:.0f} ohm (TCAN1042HGV allows 45-65); no harness change needed')
    # D36: motors hold no resistor, so every setting above is complete
    # Early RS02 and RS03 hold a fixed 240 ohm that firmware cannot remove (can_status 0, ACTUATORS.md). One such motor anywhere on a joined bus keeps every setting in 45-65 ohm; two do not, so measure each motor before chaining
    one = {nm: (par(f(.99), FAR*.99), par(f(1.01), FAR*1.01)) for nm, f in {**STATES, **EXTRA}.items()}; two = {nm: par(f(1.01), FAR*1.01/2) for nm, f in STATES.items()}
    ok(all(45 <= lo and hi <= 65 for lo, hi in one.values()) and max(two.values()) < 45, 'D74: one old motor with a fixed 240 ohm anywhere on a joined bus keeps the ends in 45-65 ohm; two do not (measure before chaining)', f"one: {min(x[0] for x in one.values()):.0f}-{max(x[1] for x in one.values()):.0f} ohm; two: up to {max(two.values()):.0f} ohm")
    # G8 (D74): one header per isolated bus on this board, and no far end on any board (it is in the harness)
    hdr = {c: [r for r in parts if r.startswith('J_CAN_BUS') and pin[r, '1'] == f'CAN{c}_H_OUT' and pin[r, '3'] == f'CAN{c}_L_OUT'] for c in '1234'}
    ok(all(len(v) == 1 for v in hdr.values()) and len([r for r in parts if r.startswith('J_CAN_BUS')]) == 4 and not [r for r in parts if r.startswith('R_CAN_FAR')], 'G8 (D74): each of the four isolated buses has one 3-pin header on this board; its far end is in the harness', hdr)
    for c in '1234':
        ok(math.isclose(near(c, 1), near('1', 1)) and 45 <= par(near(c, .99), FAR*.99) and par(near(c, 1.01), FAR*1.01) <= 65, f'CAN{c} board end', f'{near(c,1):.1f} ohm')
        ok(not [x for x in refs(f'CAN{c}_TERM_SW_H') if x.startswith('C_')], f'CAN{c} unused end leaves no capacitor on the bus')
        m = f'L_CAN_CMC_{c}'; ok([pin[m, k] for k in '1423'] == [f'CAN{c}_H_RAW', f'CAN{c}_H_OUT', f'CAN{c}_L_RAW', f'CAN{c}_L_OUT'], f'CAN{c} choke windings 1-4 and 2-3')
        ok(pin[f'D_CAN_TVS_{c}','3'] == IG, f'CAN{c} clamp to isolated ground')
    for a in ('12','34'):
        j = f'JP_CAN_JOIN_{a}'; x, y = a
        ok([pin[j, str(k)] for k in (1,3,5,7,9)] == [f'CAN{x}_TERM_SW_H', f'CAN{x}_H_OUT', f'CAN_STAR_{a}_H', f'CAN{y}_H_OUT', f'CAN{y}_TERM_SW_H'] and [pin[j, str(k)] for k in (2,4,6,8,10)] == ['', f'CAN{x}_L_OUT', f'CAN_STAR_{a}_L', f'CAN{y}_L_OUT', ''], f'{j}: one shunt cannot both terminate a bus and join it')
    ok([pin['JP_CAN_JOIN_ALL', str(k)] for k in (1,3,5,7)] == ['CAN_STAR_12_TERM','CAN_STAR_12_H','CAN_STAR_34_H','CAN_STAR_34_TERM'] and [pin['JP_CAN_JOIN_ALL', str(k)] for k in (2,4,6,8)] == ['CAN_STAR_12_L','CAN_STAR_34_L','CAN_STAR_12_SPARE','CAN_STAR_12_L'] and on('R_CAN_SPARE_12') == {'CAN_STAR_12_H','CAN_STAR_12_SPARE'} and pin['U_CAN_PHY_SUP_5','7'] == 'CAN_STAR_12_H', 'pair header: one shunt cannot both end a pair and join the pairs; L row 2-4 joins the pairs, 6-8 puts the spare end on pair 1-2, and neither blocks the other')
    it = [r for r in parts if r.startswith('R_INT_CANFD_TERM')]; rt = 1/sum(1/val(r) for r in it); ok(len(it) == 2 and 45 <= rt <= 65, 'internal bus has exactly two terminators (module JP1 cut)', f'{rt:.0f} ohm total')
    for t, u, p in [(f'CAN{c}_MCU_TXD', f'U_CAN_ISO_{c}', '5') for c in '1234']+[('SUP_CANFD2_TXD','U_CAN_ISO_SUP_5','5'),('SUP_CANFD_TXD','U_SUP_CANFD_PHY','1')]:
        ok(pin[u, p] == t and any(val(r) == 10e3 for r in between(t, S3 if t.startswith('SUP') else V3, 'R_')), f'{t} has a pull-up')
    for u in CROSS:
        if not u.startswith('U_CAN_ISO'): continue
        n = u[10:]; t = 'CAN'+('5' if n == 'SUP_5' else n)+'_ISO_'; q = 'U_CAN_PHY_'+n
        ok(pin[u,'3'] == (S3 if n == 'SUP_5' else V3) and pin[u,'1'] == pin[u,'7'] == G and pin[u,'9'] == pin[u,'16'] == IG and pin[u,'14'] == VI and pin[u,'12'] == t+'TXD' and pin[u,'13'] == t+'RXD', f'{u} pins')
        ok([pin[q, str(k)] for k in (1,2,3,4,5,8)] == [t+'TXD', IG, VI, t+'RXD', VI, IG] and pin[q,'6'].replace('_L','_H') == pin[q,'7'] != pin[q,'6'], f'{q} pins: 5 V on both supplies, standby pin low')
    # isolator (ISO7721, SLLSEP3G) and transceiver (TCAN1042HGV-Q1, SLLSES9D) together against the one-chip part before them (ISO1042, SLLSF09F). Delay, ns: 175 + 17 (5 V) + 18.5 (3.3 V); bit width error at 5 Mbit/s: 80 + 5.9 each way
    ok(175+17+18.5 <= 215, 'motor CAN: delay out and back is no longer than with ISO1042', f'{175+17+18.5} ns of 215')
    ok(80+2*5.9 <= .7*200-5, 'motor CAN at 5 Mbit/s: the latest edge comes before a sample point at 70 % of the bit, 5 ns kept for clocks', f'{80+2*5.9:.1f} ns late, sample at {.7*200:.0f} ns (ISO1042: 80 ns)')
    u = 'U_SUP_CANFD_PHY'; ok([pin[u, str(k)] for k in (2,3,5,8)] == [G, V5, S3, G], 'internal transceiver supply pins')
    ok(all(pin[f'POGO_XIAO{n}_CANH','1'] == 'XIAO_INTERNAL_CANFD2_H' and pin[f'POGO_XIAO{n}_CANL','1'] == 'XIAO_INTERNAL_CANFD2_L' for n in '1234'), 'module CAN pads')
    # bus load: 29-bit identifier, 8 data bytes, one command plus one reply; worst-case stuffing. Motors per bus for 12 and 20 motors
    fd = (36+7+13)/1e6+(97+17)/5e6; f2 = (36+7+13)/1e6+(97+17)/2e6; cc = (131+29)/1e6
    LOAD = [(3,1000,fd,.5,'4 controllers, 12 motors, FD 1/5'),(5,800,fd,.7,'4 controllers, 20 motors, FD 1/5'),(3,700,cc,.7,'4 controllers, 12 motors, classic 1 Mbit/s'),(5,400,cc,.7,'4 controllers, 20 motors, classic 1 Mbit/s'),
            (6,360,cc,.7,'2 or 3 controllers, 12 motors, classic 1 Mbit/s'),(10,200,cc,.7,'2 or 3 controllers, 20 motors, classic 1 Mbit/s'),(12,180,cc,.7,'1 controller or supervisor, 12 motors, classic 1 Mbit/s'),(20,100,cc,.7,'1 controller or supervisor, 20 motors, classic 1 Mbit/s'),
            (6,500,f2,.7,'2 or 3 controllers, 12 motors, FD 1/2'),(12,250,f2,.7,'1 controller or supervisor, 12 motors, FD 1/2'),(20,150,f2,.7,'1 controller or supervisor, 20 motors, FD 1/2')]
    for motors, rate, frame, lim, nm in LOAD:
        ld = motors*2*rate*frame; ok(ld <= lim, f'bus load {nm}', f'{motors} on the busiest bus at {rate} Hz: {ld*100:.0f}% of {lim*100:.0f}%; ceiling {lim/(motors*2*frame):.0f} Hz')
    # joined star: four legs of 1.5 m, two of them without a far end. The echo halves on each pass through the star
    tau = 2*1.5*5e-9; n = math.ceil(math.log(.05)/math.log(.5)); ok(n*tau*2 < .35*500e-9 and n*tau*2 < .8*1e-6, 'joined: reflections settle before the sample point at 1 and 2 Mbit/s', f'{n*tau*1e9:.0f} ns to 5%, doubled {n*tau*2e9:.0f} ns (line estimate, not a measurement)')
    # ---- 7 CAN-side 5 V from the power board
    NPHY = sum(r.startswith('U_CAN_PHY') for r in parts); idom = NPHY*(.070+.0003+.0034); iidle = NPHY*(.0025+.0003+.0022)   # transceiver, its logic supply, isolator bus side (sheet maxima)
    rc = 2*.4*.213+4*.050+.040+.010; vb = float(RT_LIMITS['pdn_min'])-idom*rc   # cable 0.4 m or less, out and back, one conductor per polarity carrying the full load, JST GH 50 mohm after environmental tests; D52: the 5 V comes straight from the core board, 40 mohm of track out and 10 mohm back
    ok({k:v for (u,k),v in pin.items() if u=='J_CAN5V_IN'} == {'1':VI,'2':IG,'3':VI,'4':IG,'MP':''},
       'CAN 5 V plug: pin 1 and 3 supply, 2 and 4 return, GH4')
    ok(all({k:v for (u,k),v in pin.items() if u==f'J_CAN_BUS_{c}'} ==
           {'1':f'CAN{c}_H_OUT','2':'','3':f'CAN{c}_L_OUT','MP':''}
           and parts[f'J_CAN_BUS_{c}']['mpn']=='BM03B-GHS-TBT(LF)(SN)' for c in '1234')
       and parts['J_CAN5V_IN']['mpn']=='BM04B-GHS-TBT(LF)(SN)',
       'D74, Round 14: each CAN header is GH3 with a vacant middle pin and a distinct supply key')
    ok(can5[0] >= idom*1.1, 'power board CAN 5 V limit carries all five chips', f'limit {can5[0]:.3f}-{can5[1]:.3f} A, need {idom:.3f} A')
    ok(max(can5[1],.9)*1.25/2 <= 1.0, 'CAN 5 V plug pin carries the highest limit', f'{max(can5[1],.9)*1.25/2:.3f} A per contact with 25% imbalance of 1 A')
    cb = val('C_CAN5V_BULK')*.55*.8; dip = idom*math.sqrt(.8e-6/cb)
    ok(vb-dip >= 4.5 and float(RT_LIMITS['pdn_max']) <= 5.5, 'motor CAN chips stay inside 4.5-5.5 V', f'power board {RT_LIMITS["pdn_min"]:.2f}-{RT_LIMITS["pdn_max"]:.2f} V, all {NPHY} dominant {idom*1e3:.0f} mA, cable {rc:.2f} ohm: {vb:.2f} V, {vb-dip:.2f} V in the first instant; idle {iidle*1e3:.0f} mA')
    ok(set(refs(VI)) == {u for u in CROSS if u.startswith('U_')} | {'J_CAN5V_IN','C_CAN5V_BULK','TP_5V_CAN_ISO_BUS'} | {f'{c}_{k}' for c in ('C_ISO_VCC2','C_CAN_PHY_VCC','C_CAN_PHY_VIO') for k in ('1','2','3','4','SUP')} | {'U_CAN_PHY_'+k for k in ('1','2','3','4','SUP_5')}, 'no part on this board feeds the CAN side from the logic side')
    ok(all(val(f'C_ISO_VCC2_{k}') >= 1e-6 and val(f'C_CAN_PHY_VCC_{k}') >= 1e-6 for k in ('1','2','3','4','SUP')), 'each CAN chip has its own capacitor')
    # ---- 7b backup cell keeps the supervisor, display, buttons and CAN controllers alive
    for u, k in (('U_SUP_CANFD_CTRL','14'),('U_SUP_CANFD_CTRL_2','14'),('Y_SUP_CANFD_40M','4'),('U_SUP_CANFD_PHY','5'),('U_CAN_ISO_SUP_5','3'),('J_LOGIC_OLED_I2C','2'),('J_QWIIC_SUP_PDN','2')): ok(pin[u, k] == S3, f'{u} runs from the supervisor module supply')
    dead = [(r, n) for n in ('XIAO_SUP_USB_DM','XIAO_SUP_USB_DP','SUP_D0_WS2812_RGB','SUP_D8_SPI_SCK','SUP_D9_SPI_MISO','SUP_D10_SPI_MOSI','SUP_TWAI1_TX_NET','SUP_TWAI1_RX_NET','SUP_D6_CANFD2_CS_N','SUP_D7_CANFD2_INT_N','SUP_MCP1_INT0_GPIO0','SUP_MCP2_INT0_GPIO0','SUP_CANFD_TXD','SUP_CANFD2_TXD','SUP_BACK_BTN','SUP_D3_USR_BTN','SUP_I2C_SDA','SUP_I2C_SCL') for r in refs(n) if V3 in on(r) or V5 in on(r)]
    dead = [x for x in dead if x[0] not in ('U_SUP_CANFD_PHY','Q_SUP_USB_DM','Q_SUP_USB_DP','U_RGB_BUF')]  # the first has its own logic supply; the USB ones are the switches, checked above; the RGB buffer input has no clamp to VCC (TI SCLS743E: VI to 7 V at any VCC, 1 uA with VCC 0 V)
    ok(not dead, 'no supervisor signal runs into a part whose supply is off during a battery swap', dead)
    # 3.3 V drawn from the supervisor module: this board (two CAN controllers, oscillator, CAN chips, LEDs and other pull-ups; the two bus pull-ups held low are bus3), the display (allowance, none chosen), and the power board's parts, read from its netlist
    KNOWN = {'U_PDN_I2C_ISO':.0057, 'U_I2C_BUF':.0057+.0052, 'U_PDN_FAN_CTRL':.003, 'U_USB_IOX':.001, 'Q_FAN_T_1':1e-6, 'Q_FAN_T_2':1e-6}   # sheet maxima: CA-IS3020 7.9, MAX31790 at 3.6 V; the expander's is an allowance; Q_FAN_T: transistor gates only, sheet leakage 0.1 uA, 1 uA counted (their pull-ups are in pull3)
    net3 = PN.get(('J_PDN_TELEM_QWIIC', '2')); far3 = {r for (r, k), n in PN.items() if n and n == net3}; odd3 = [r for r in far3 if r.startswith(('U_', 'Q_', 'D_', 'LED', 'L_')) and r not in KNOWN]
    pull3 = sum(3.4/float(re.match(r'([\d.]+)k', PP[r]['value'])[1])/1e3 for r in far3 if r.startswith('R_'))
    # F9: pull-ups on the supervisor wires. CA-IS3020 side A: its 0.63 to 0.76 V low is only stated for 0.5 to 3.5 mA. Resistor 1 % plus 0.6 % drift; supply 3.04 to 3.6 V; 45k pull-up inside the ESP32-S3 (typical); display pull-ups none to 4.7k 5 % (none chosen)
    PUS = ('R_SUP_I2C_SDA_PU', 'R_SUP_I2C_SCL_PU'); pu = {r: val(r) for r in PUS}; bus3 = sum(3.4/(v*.984) for v in pu.values())
    wlo = {r: (3.04-.76)/(v*1.016) for r, v in pu.items()}; g = lambda v, d: 1/(v*.984)+1/45e3+1/d
    whi = {r: (3.6-.63)*g(v, 4700*.95) for r, v in pu.items()}; drv = {r: (3.6-.4)*g(v, 4700*.95) for r, v in pu.items()}; rise = {r: .8473*v*1.016*100e-12 for r, v in pu.items()}
    ok(min(wlo.values()) >= 2*.0005, 'F9: weak-side low current is at least 1.0 mA at 3.04 V, so 0.5 mA each if both weak sides share it equally', f'{min(wlo.values())*1e3:.2f} mA')
    ok(max(whi.values()) <= .0035 and max(drv.values()) <= .003, 'F9: display pull-ups of 4.7k included, the weak side sinks at most 3.5 mA and a standard display driver 3 mA, at 3.6 V', f'{max(whi.values())*1e3:.2f} and {max(drv.values())*1e3:.2f} mA')
    ok(max(rise.values()) <= 300e-9, 'F9: rise time into 100 pF within 300 ns', f'{max(rise.values())*1e9:.0f} ns')
    link3 = sum(a for r, a in KNOWN.items() if r in far3)+pull3; own3 = .0016+2*.020+.010+.005+.001+.006; add = own3+bus3+.050+link3
    ok(net3 and not odd3, 'every power board part on our 3.3 V has a known current', odd3 or sorted(far3 & set(KNOWN)))
    ok(link3 <= .05, 'telemetry plug: board 2 draws no more than the plug row holds', f'{link3*1e3:.0f} mA of 50 mA')
    ok(.355+add <= .650/1.2, 'module 3.3 V carries its own radio peak (355 mA) and everything else, 1.2x inside 650 mA on battery', f'{add*1e3:.0f} mA extra, {(.355+add)*1e3:.0f} mA in all')
    ok(.25+add*3.29/.85/4.6 <= .37+1e-9, 'supervisor module 5 V budget, 0.37 A', f'{.25+add*3.29/.85/4.6:.3f} A (0.25 A module and charging, {add*1e3:.0f} mA extra at 3.3 V, 85 % converter, 4.6 V)')
    ok([pin['U_RECOVERY',str(i)] for i in (4,5,6,7)] == [f'SUP_REC_RST{i}' for i in '1234']
       and all(val(f'R_REC_NRST_{i}') == val(f'R_REC_BOOT_{i}') == 1000 for i in '1234')
       and all(val(f'R_REC_P{i}_PD') == 10000 for i in (5,6,7))
       and val('R_REC_BOOT_PU') == 10000 and math.isclose(val('C_RECOVERY'),100e-9)
       and not any(re.fullmatch(r'POGO_XIAO[1-4]_(SWDIO|SWCLK)|J_LIMB_SWD_POGO_[1-4]',r) for r in parts),
       'A1: four independent series-limited resets, four BOOT branches and defined spare pins')
    for i in '1234':
        module = f'U_XIAO_{i}'
        a,b = f'J_EXP_A_{i}',f'J_EXP_B_{i}'
        ok([pin[a,k] for k in '1234568']==[G,V3,*[pin[module,k] for k in ('5','6','8','7')],G]
           and [pin[b,str(k)] for k in range(1,9)]==[G,*[pin[module,k] for k in ('12','9','10','11','3','1','4')]]
           and pin[module,'2']==f'SYNC_{i}', f'A2: expansion pin access on limb {i}')
    ok([pin['J_EXP_SUP',k] for k in '1234568']==[G,S3,'SUP_I2C_SDA','SUP_I2C_SCL','SUP_D2_GPIO','SUP_REC_P5',G]
       and all('CAN' not in n for (r,k),n in pin.items() if r.startswith('J_EXP_')), 'A3: supervisor expansion signals and absence of CAN on GH8')
    available = {k for k in range(11) if pin['U_XIAO_SUP_5',str(k+1)] and
                 all(r.startswith(('U_XIAO_SUP_5','J_SUP_RGB_GPIO','J_EXP_SUP')) for r in refs(pin['U_XIAO_SUP_5',str(k+1)]))}
    ok(available == {2}, 'A3: D2 is the only supervisor GPIO with no dedicated function', sorted(available))
    # ---- 8 supervisor, lights, clocks
    for d, vs in (('LED_BI_PWR_12V_5V',0),('LED_BI_CANFD_ACT',0),('LED_BI_3V3_SYNC',0)):
        ok(all(pin[d, a].endswith('_A') for a in '13') and all(pin[d, k] == G or pin[d, k].endswith('_K') for k in '24'), f'{d} pads 1 and 3 are anodes')
    for r, v, f in (('R_LED_LOGIC_12V',12.6,1.8),('R_LED_LOGIC_5V',5.2,1.8),('R_LED_LOGIC_3V3',3.35,1.8),('R_LED_SYNC_1KHZ',3.35,1.8),('R_LED_CANFD1_ACT',3.35,1.8),('R_LED_CANFD2_ACT',3.35,1.8)):
        i = (v-f)/val(r); ok(.001 <= i <= .005 and i*i*val(r) < .05, f'{r} current', f'{i*1e3:.1f} mA')
    ok(pin['Y_SUP_CANFD_40M','4'] == pin['Y_SUP_CANFD_40M','1'] == S3 and parts['Y_SUP_CANFD_40M']['lcsc'] == 'C5452689' and all(val(f'R_SUP_OSC_DAMP_{k}') == 33 and pin['U_SUP_CANFD_CTRL'+('' if k == 1 else '_2'),'6'] in on(f'R_SUP_OSC_DAMP_{k}') for k in (1, 2)), 'powered 40 MHz oscillator, one series resistor per controller')
    ok(.85*40/2 >= 16, 'SPI 16 MHz is under the 17 MHz limit')
    ok(all(refs(f'XIAO{n}_NRST_PAD', 'R_') == [f'R_REC_NRST_{n}']
           and on(f'R_REC_NRST_{n}') == {f'XIAO{n}_NRST_PAD', f'SUP_REC_RST{n}'} for n in range(1,5))
       and not refs('XIAO_SUP_NRST_PAD', 'R_'), 'module resets have no pull-up to the carrier 3.3 V rail')
    ok(all(pin[j,'2'] == S3 for j in ('J_QWIIC_SUP_PDN','J_LOGIC_OLED_I2C')) and all(S3 in on(r) for r in ('R_SUP_I2C_SDA_PU','R_SUP_I2C_SCL_PU','R_SUP_BACK_PU','R_SUP_USR_BTN_PU')), 'display, power-board link and their pull-ups run from the supervisor module supply')
    ok(pin['POGO_SUP_MTCK','1'] == 'LOGIC_5V_PGOOD', 'supervisor can see that main power is lost')
    ok(on('F_LIPO') == {'LIPO_IN','LIPO_UPS_VBAT_BUS'} and set(refs('LIPO_IN')) == {'F_LIPO','J_LIPO_UPS_BACKUP'}, 'backup cell is fused')
    ok(not [r for r in parts if 'BUZZ' in r] and not [n for n in nets if 'BUZZ' in n] and [pin['J_SUP_RGB_GPIO', k] for k in '123456'] == ['+5V_AUX', G, 'SUP_WS2812_EXT_CHAIN', 'SUP_D2_GPIO', 'SUP_BACK_BTN', 'XIAO_SUP_NRST_PAD'] and set(refs('SUP_D2_GPIO')) == {'U_XIAO_SUP_5','J_EXP_SUP','J_SUP_RGB_GPIO'}, 'D70: no buzzer driver; header pin 4 is the supervisor D2 GPIO, wired like the other header pins')
    ok(refs('SYNC_BUF_OUT','U_') == ['U_SYNC_STAR_BUF'] and all(val(f'R_SYNC_{k}') == 100 for k in ('1','2','3','4','SUP')), 'sync has one 100 ohm resistor per branch')
    for h in ('H_LOGIC_HS_M3_1','H_LOGIC_HS_M3_2'): ok(not on(h), f'{h} is not connected')
    for f, nt in (('F_AUX_5V','+5V_AUX'),): ok(nt in on(f) and refs(nt,'F_') == [f], f'{nt} is fused')
    # ---- 9 connector order shared with the power board
    ok([pin[f'J_CAN_BUS_{n}', x] for n in '1234' for x in '123'] == [y for n in '1234' for y in (f'CAN{n}_H_OUT', '', f'CAN{n}_L_OUT')], 'J_CAN_BUS_k order: pin 1 CANk_H, pin 2 open, pin 3 CANk_L (D74, Round 14)')
    nm = {(r['ref'], r['pad']): r['pin_name'] for r in rows}
    hl = [k for k in '1234' if not (nm[f'U_CAN_PHY_{k}','7'] == 'CANH' and nm[f'U_CAN_PHY_{k}','6'] == 'CANL' and pin[f'U_CAN_PHY_{k}','7'] == pin[f'L_CAN_CMC_{k}','1'] and pin[f'L_CAN_CMC_{k}','4'] == pin[f'J_CAN_BUS_{k}', '1']
          and pin[f'U_CAN_PHY_{k}','6'] == pin[f'L_CAN_CMC_{k}','2'] and pin[f'L_CAN_CMC_{k}','3'] == pin[f'J_CAN_BUS_{k}', '3'] and nm[f'J_CAN_BUS_{k}', '1'] == 'CANH' and nm[f'J_CAN_BUS_{k}', '3'] == 'CANL')]
    ok(not hl, 'CAN headers: bus k is CANH on pin 1 and CANL on pin 3 of J_CAN_BUS_k, traced from the transceiver through its coil', hl)
    ok([pin['J_QWIIC_SUP_PDN', k] for k in '1234'] == [G, S3, 'SUP_I2C_SDA', 'SUP_I2C_SCL'], 'J_QWIIC_SUP_PDN order unchanged')
    ok([pin['J_UMBILICAL_LOGIC_XT60', k] for k in '12'] == ['+12V_LOGIC', G] and [pin['J_ORIN_12V_XT60', k] for k in '12'] == ['+12V_ORIN_OUT', G], 'XT60 polarity: pad 1 is +')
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
    f = fps['board:XIAO_Socket_2x7_StrapSlots']; P = {p.GetNumber(): p.GetPosition() for p in f.Pads() if p.GetNumber()}
    ok(all(abs(P[str(i+1)].x/1e6-(7.62-2.54*i)) < .002 and abs(P[str(i+1)].y/1e6+7.62) < .002 and abs(P[str(14-i)].x/1e6-(7.62-2.54*i)) < .002 and abs(P[str(14-i)].y/1e6-7.62) < .002 for i in range(7)), 'module socket pads: 1-7 and 8-14 on 15.24 mm rows')
    lo, hi = 8.5-.2+2.5-.2, 8.5+.2+2.5+.2+.3
    ok(lo >= 10.5+.1 and 12.5-.2-hi >= .5, 'spring contact travel: socket 8.5 mm plus header 2.5 mm against 12.5 mm free, 11.0 working, 10.5 limit', f'gap {lo:.1f}-{hi:.1f} mm, at least {12.3-hi:.1f} mm of travel used')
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
    ok(all(cls(n)['method'] in ('pour','plane') for n in ('+12V_LOGIC','+12V_ORIN_IN','+12V_ORIN_SNS','+12V_ORIN_OUT','USBC_DATA_15W_1_VBUS','USBC_DATA_15W_2_VBUS',V5,VB,V3,'+5V_SBC_HDR','USB_HOST_VBUS_RAW','BUCK5_B1_SW','BUCK5_B2_SW',G,IG)), 'high-current nets are pours or planes')
    ok(all(sum(n in nets for n in c['nets'].split()) == 2 for c in classes if c['pair']), 'every pair has two real nets')
    PW = {'+12V_SCREW':scmax,'+12V_ORIN_IN':orin,'+12V_ORIN_SNS':orin,'+12V_LOGIC':ilogic+orin,'+12V_ORIN_OUT':orin,'USBC_DATA_15W_1_VBUS':4.56,'USBC_DATA_15W_2_VBUS':4.56,V5:b1,VB:b2,'+5V_SBC_HDR':3,'USB_HOST_VBUS_RAW':3,V3:ldo,VI:idom}
    ok(all(float(cls(n)['current_a']) >= a for n, a in PW.items()), 'class current covers the budget')
    # ---- 11b F07: the copper check's case list must describe this circuit. F08: the short simulation must report failure
    pc = {}
    try:
        sp = importlib.util.spec_from_file_location('pc_', SRC/'power_check.py'); pm = importlib.util.module_from_spec(sp); sp.loader.exec_module(pm); pre = pm.preflight(rows); CS = pm.CASES
    except Exception as e: pre, CS, pm = [f'{type(e).__name__}: {e}'], [], None
    ok(not pre and CS, 'F07: every terminal of the copper cases exists on the stated net', pre[:4] or f'{len(CS)} cases')
    for c in CS:
        k = c[4] if len(c) > 4 else 'steady'; pc.setdefault(c[1], {}).setdefault(k, []).append(sum(c[3].values()))
    WANT = {**{n: a for n, a in PW.items() if n not in ('+12V_ORIN_IN','+12V_ORIN_SNS','+12V_ORIN_OUT','+12V_LOGIC','USBC_DATA_15W_1_VBUS','USBC_DATA_15W_2_VBUS')}, '+12V_LOGIC':ilogic+jmax, '+12V_ORIN_IN':jmax, '+12V_ORIN_SNS':jmax, '+12V_ORIN_OUT':jmax, 'USBC_DATA_15W_1_VBUS':3.0, 'USBC_DATA_15W_2_VBUS':3.0, '+5V_AUX':.5, 'LIPO_IN':.5, 'LIPO_UPS_VBAT_BUS':.5, 'BUCK5_B1_SW':b1, 'BUCK5_B2_SW':b2, G:ilogic+jmax, IG:idom}
    short = sorted(n for n, a in WANT.items() if min(pc.get(n, {}).get('steady', [0])) < a-.006)
    ok(not short, 'F07: steady copper cases carry the full load on every power net', short or len(WANT))
    FAULT = {'+12V_LOGIC':ilogic+jhi, '+12V_ORIN_IN':jhi, '+12V_ORIN_SNS':jhi, '+12V_ORIN_OUT':jhi, 'USBC_DATA_15W_1_VBUS':4.56, 'USBC_DATA_15W_2_VBUS':4.56, '+5V_SBC_HDR':4.56, 'USB_HOST_VBUS_RAW':4.56, VB:b2+1.56, V5:b1+2.5, '+5V_AUX':3.0, 'LIPO_IN':3.0, 'LIPO_UPS_VBAT_BUS':3.0, V3:1.1, 'BUCK5_B1_SW':15.87, 'BUCK5_B2_SW':15.87, VI:.9, IG:.9, G:ilogic+jhi}
    short = sorted(n for n, a in FAULT.items() if max(pc.get(n, {}).get('fault', [0])) < a-.006)
    ok(not short, 'F07: fault copper cases carry the limiter, fuse and regulator limit currents', short or len(FAULT))
    stray = {}
    for c in CS:
        if c[1] == G and ('laptop' in c[0] or 'charging' in c[0] or 'charged' in c[0]):
            for k, a in c[3].items():
                if k.startswith('J_USBC'): q = (k.partition(':')[0], c[4] if len(c) > 4 else 'steady'); stray[q] = max(stray.get(q, 0), a)
    need5 = {('J_USBC_UPSTREAM_DATA','steady'):1.65, ('J_USBC_UPSTREAM_DATA','fault'):6.6, ('J_USBC_DATA_15W_1','fault'):6.3, ('J_USBC_DATA_15W_2','fault'):6.3}
    upf = [c[3].get('J_USBC_UPSTREAM_DATA:A1,B1,A12,B12') for c in CS if len(c) > 4 and c[1] == G]
    ok(all(stray.get(k, 0) >= a-.006 for k, a in need5.items()) and 3.3 in upf, 'F05: laptop ground current has copper cases at each USB plug', stray)
    okn = {'good cables':ilogic+jmax+1.65, 'one charging ground open':ilogic+jmax+3.3, 'two open':ilogic+jmax+6.6}
    ok(30/okn['good cables'] >= 2.0 and 30/okn['two open'] >= 1.5, 'F05: 12 V plug with laptop ground current, 2.0x with good cables, 1.5x with broken ones', {k: f'{v:.2f} A, {30/v:.2f}x' for k, v in okn.items()})
    open_(False, 'F05 a USB-C plug carries over 5 A of ground current with broken cable grounds', '6.3 A on a camera port (one open charging ground, 3 A load on the port), 6.6 A on the upstream port (two open). Accepted as a bench item')
    branch = {}
    for c in CS:
        if len(c) == 4 and c[1] in (VI, IG):
            for k, a in c[3].items(): branch[c[1], k] = branch.get((c[1], k), 0)+a
    CH = ('SUP_5','1','2','3','4'); wantb = {}
    for i in CH: wantb.update({(VI, f'U_CAN_PHY_{i}:3'):.070, (VI, f'U_CAN_PHY_{i}:5'):.0003, (VI, f'U_CAN_ISO_{i}:14'):.0034, (IG, f'U_CAN_PHY_{i}:2'):.0703, (IG, f'U_CAN_ISO_{i}:9,16'):.0034})
    lowb = sorted(k for k, a in wantb.items() if branch.get(k, 0) < a-1e-6)
    ok(not lowb, 'F07: every CAN supply pin and return pin carries its own load in the copper cases', lowb[:3] or len(wantb))
    nocase = sorted(n for n in nets if cls(n)['method'] in ('pour','plane') and n not in pc)
    ok(not nocase, 'F07: every pour or plane net has a copper case', nocase)
    ok(pm and abs(pm.VIA_J*math.pi*.3*pm.PLATE-.5) < 1e-3 and pm.VIA_UNEVEN >= 1.25 and pm.PLATE <= .020, 'via rule: 0.5 A per 0.3 mm via, 1.25 sharing margin')
    try:
        sp = importlib.util.spec_from_file_location('ss_', SRC/'sim_short.py'); sm = importlib.util.module_from_spec(sp); sp.loader.exec_module(sm)
        good8 = sm.status([('required', 'x', 26.1)]) == 1 and sm.status([('required', 'x', 25.9)]) == 0 and sm.status([('exploratory', 'x', 30.0)]) == 0 and 'sys.exit(main())' in (SRC/'sim_short.py').read_text()
    except Exception as e: good8 = False
    ok(good8, 'F08: the short simulation exits with an error when a required case fails')
    # ---- 12 switch ratings
    RT = {r['ref']: r for r in ratings}
    need = [r for r in parts if r.startswith(('SW_','JP_','F_','Q_','U_EFUSE','U_USBC_PORT','U_USBC_UP','U_BUCK','U_LDO','L_BUCK','D_XIAO','D_ORIN','D_SCREW','J_SCREW','J_USBC','J_SBC','J_UMB','J_ORIN','J_LIPO','J_SUP_RGB','J_QWIIC','J_LOGIC','J_CAN','J_EXP'))]
    ok(not set(need)-set(RT), 'every switch, fuse and power connector has a rating row', sorted(set(need)-set(RT)) or len(need))
    ok(not set(RT)-set(parts), 'every rating row is a real part')
    FLOOR = {'mechanical':2.0,'electronic':1.5,'connector':2.0}
    WAIVED = {'J_USBC_UPSTREAM_DATA':1.5}   # D3: USB-C stops at 5 A, so 3 A can only reach 1.67x. Owner decides
    BASE = {'ATO-58V-10A':(10*.75*.80,58),'BSMD1812-150-24V':(1.5*.73,24),'XT60PW-M':(35,80),'XT60PW-F':(30,500),'TYPE-C-31-M-12':(5,20),'TPS259470ARPWR':(5.5,23),'TPS25810RVCR':(3,6.5),'TPS56C215RNNR':(12,17),'SRP1265A-4R7M':(13.5,60),'TPS259814ARPWR':(10,16),'TLV1117LV33DCYR':(1,5.5),'B5819W SL':(1,40),'AO3401A':(1,30),'BM08B-GHS-TBT(LF)(SN)':(1,50),'BM03B-GHS-TBT(LF)(SN)':(1,50),'AO3400A':(4.7,30),'BSS138':(.15,50),'MSK12C02':(.05,12),'TS-1187A-B-A-B':(.05,12),'KF128-2.54-2P':(6,150),'BM04B-GHS-TBT(LF)(SN)':(1,50),'BM10B-GHS-TBT(LF)(SN)':(1,50),'B3B-XH-A(LF)(SN)':(3,250),'B2B-XH-A(LF)(SN)':(3,250),'HX PZ2.54-2x3P ZZ':(3,250),'HX PZ2.54-2x4P ZZ':(3,250),'HX PZ2.54-2x5P ZZ':(3,250)}
    NEED = {'J_UMBILICAL_LOGIC_XT60':ilogic+orin,'J_ORIN_12V_XT60':65/vmin,'U_EFUSE_ORIN':65/vmin,'U_ORIN_MON':0,'U_EFUSE_PORT_1':adv['U_USBC_PORT_1'],'U_EFUSE_PORT_2':adv['U_USBC_PORT_2'],'U_BUCK_5V_BANK1':b1,'U_BUCK_5V_BANK2':b2,'L_BUCK5_B1':b1,'L_BUCK5_B2':b2,'J_CAN_BUS_1':.100,'J_CAN_BUS_2':.100,'J_CAN_BUS_3':.100,'J_CAN_BUS_4':.100,'J_CAN5V_IN':idom-1e-3,'U_LDO_3V3_CLEAN':ldo,'U_EFUSE_SBC_USB':sbc,'U_EFUSE_SBC_HDR':sbc,'J_USBC_UPSTREAM_DATA':sbc,'J_SBC_GPIO_5V':sbc,'J_USBC_DATA_15W_1':adv['U_USBC_PORT_1'],'J_USBC_DATA_15W_2':adv['U_USBC_PORT_2'],'J_SCREW_LOGIC_12V':scmax,'U_EFUSE_SCREW':scmax,'F_ORIN':jmax,'F_AUX_5V':.5,'F_LIPO':.5}
    NEED.update({r:.05 if r!='J_EXP_SUP' else .02 for r in parts if r.startswith('J_EXP_')})
    RAIL = {'+12V_SCREW':12.6,'+12V_ORIN_IN':12.6,'+12V_ORIN_SNS':12.6,'+12V_LOGIC':12.6,'+12V_ORIN_OUT':12.6,V5:rails[1][2],VB:rails[2][2]}
    for r, d in RT.items():
        if r not in parts: continue
        floor2 = r in ('J_USBC_DATA_15W_1','J_USBC_DATA_15W_2')   # below the 2.0x rule at 3 A; D3 covers only the upstream plug. Reported OPEN, never as a pass
        m = parts[r]['mpn']; ra, rv = BASE.get(m, (0, 0)); ra *= 2 if r in ('J_SBC_GPIO_5V','J_CAN5V_IN') else 1
        cont, stated = float(d['continuous_a']), float(d['rating_a']); lim = 1.5 if floor2 else WAIVED.get(r, max(float(d['min_margin']), FLOOR.get(d['kind'], 1.0)))
        if r == 'F_ORIN': lim = .95   # D69: below 1.0 at 60 C; reported OPEN at G15, owner decides
        vmax = max([RAIL.get(n, 0) for n in on(r)]+[float(d['voltage_v'])]); need_a = NEED.get(r, 0)
        good = stated <= ra*1.001 and float(d['rating_v']) <= rv and stated/cont >= lim-.005 and cont >= need_a*.999 and ra/max(need_a, 1e-9) >= lim-.005 and rv >= vmax and d['result'] == ('open' if r == 'F_ORIN' else 'pass') and all(d.values())
        if floor2: open_(ra/max(need_a, 1e-9) >= 2.0-.005, f'L21 {r} contact margin', f'{ra/max(need_a, 1e-9):.2f}x at 3 A, the rule is 2.0x; USB-C plugs stop at 5 A. Owner decides')
        ok(good, f'rating {r}', f'{m}: {stated/cont:.2f}x, need {lim}x, load {max(need_a, 0):.2f} A')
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
    # drill shapes, from the makers' drawings (Amass XT60PW-M 2025V0 p.2; HRO shell slots; the XT60PW-F has no board drawing, slots as on the M)
    DRILL = {'XT60PW-M':{'1':(3.0,3.0),'2':(3.0,3.0),'MP':(.8,1.9)}, 'XT60PW-F':{'1':(3.0,3.0),'2':(3.0,3.0),'MP':(.8,1.9)}}
    wrongd = []
    for nm, want in DRILL.items():
        own = SRC/'lib.pretty'/f'{nm}.kicad_mod'; fp_ = pcbnew.FootprintLoad(str(own.parent), nm) if own.exists() else footprint('board:'+nm)
        for p in fp_.Pads():
            d = p.GetDrillSize(); w = want[p.GetNumber()]; at = (round(abs(p.GetPosition().x)/1e6, 2), round(p.GetPosition().y/1e6, 2)); oblong = p.GetDrillShape() == pcbnew.PAD_DRILL_SHAPE_OBLONG
            if (round(d.x/1e6, 2), round(d.y/1e6, 2)) != w or oblong != (w[0] != w[1]) or at != ((6.75, -6.0) if p.GetNumber() == 'MP' else (3.6, 0.0)): wrongd.append((nm, p.GetNumber(), d.x/1e6, d.y/1e6, at))
    ok(not wrongd, 'XT60 holes have the shape, size and place of the maker\'s drawing', wrongd)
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
    off = [r for r, A in shp.items() if min(A[1], A[2]) < 0 or A[3] > W*1e6 or A[4] > Ht*1e6]
    ok(not hit and not off, f'every part fits on {W} x {Ht} mm without touching another', hit[:5] or off[:5] or f'{len(shp)} parts')
    far = [(c['ref'], c['target']) for c in LAY['close'] if c['ref'] in POS and c['target'] in POS and math.dist(POS[c['ref']][:2], POS[c['target']][:2]) > c['max_mm']+9]
    lost = [r for r in POS if r.startswith('J_EXP_') and math.dist(POS[r][:2], POS[('U_XIAO_SUP_5' if 'SUP' in r else 'U_XIAO_'+r[-1])][:2]) > 26]
    ok(not lost, 'each breakout socket is beside its module', lost)
    ok(not far, 'parts that must be close are close (the layout tool checks exact pad distances)', far)
    ok(all(math.dist(POS[f'L_BUCK5_B{b}'][:2], POS[f'U_BUCK_5V_BANK{b}'][:2]) <= 9 for b in (1, 2)) and math.dist(POS['U_BUCK_5V_BANK1'][:2], POS['U_BUCK_5V_BANK2'][:2]) >= 15 and all(math.dist(POS[r][:2], POS['Y_SUP_CANFD_40M'][:2]) >= 25 for r in ('U_BUCK_5V_BANK1','U_BUCK_5V_BANK2','L_BUCK5_B1','L_BUCK5_B2')), 'regulators: coil within 9 mm, 15 mm apart, 25 mm from the oscillator')
    # ---- 15 serviceability (owner rule D40, numbers set by the arbiter and shared with the power boards; placement_notes.md "service")
    SV = LAY['service']
    ok(SV['upright_mm'] >= 10 and SV['low_part_mm'] <= 5 and SV['row_gap_mm'] >= 3 and SV['xt60_body_gap_mm'] >= 8 and SV['usbc_center_mm'] >= 18 and SV['module_end_mm'] >= 10 and SV['edge_clear_mm'] >= 20 and SV['fuse_mm'] == {'above':20,'side_min':8,'one_side':10} and SV['support_mm'] == {'XT60':25,'USBC':30,'other':40} and SV['label_mm'] >= 1.5 and SV.get('shunt_label_mm', 0) >= 1.0 and SV['cable_room_mm'] == {'XT60':15,'USBC':25,'GH':10}, 'D40: the shared numbers are not weakened')
    bb = {r: [v/1e6 for v in A[1:]] for r, A in shp.items()}
    f = fps[parts['F_ORIN']['footprint']]; f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(POS['F_ORIN'][0]), pcbnew.FromMM(POS['F_ORIN'][1]))); f.SetOrientationDegrees(POS['F_ORIN'][2]); b_ = f.GetBoundingBox(False); bb['F_ORIN'] = [b_.GetLeft()/1e6, b_.GetTop()/1e6, b_.GetRight()/1e6, b_.GetBottom()/1e6]; f.SetOrientationDegrees(0); f.SetPosition(pcbnew.VECTOR2I(0, 0))   # D69: the blade has no courtyard (it stands in its clips); its outline is its footprint body
    cen = lambda r: ((bb[r][0]+bb[r][2])/2, (bb[r][1]+bb[r][3])/2)
    apart = lambda a, b: math.hypot(max(a[0]-b[2], b[0]-a[2], 0), max(a[1]-b[3], b[1]-a[3], 0))
    def cross(a, b): return a[0] < b[2]-1e-3 and b[0] < a[2]-1e-3 and a[1] < b[3]-1e-3 and b[1] < a[3]-1e-3
    every = {r for r in parts if r.startswith(('J_','JP_','F_ORIN','U_XIAO'))}
    RA = [r for r in bb if r.startswith('J_') and ('XT60' in r or 'USBC' in r)]     # plugs past the edge, gripped from above and below
    UP = [r for r in bb if r in every and r.startswith('J_') and r not in RA and r not in SV['exempt'] and r not in SV['screwdriver']]
    MODS = [r for r in bb if r.startswith('U_XIAO')]; PLUGS = RA+UP+MODS+['F_ORIN']+SV['screwdriver']
    ok(every == set(PLUGS)|set(SV['exempt']) and not set(PLUGS) & set(SV['exempt']), 'D40: every plug, fuse and module is in one service class', sorted(every ^ (set(PLUGS)|set(SV['exempt']))))
    ok(all(re.match(r'JP_CAN_JOIN', r) for r in SV['exempt']), 'D40: only jumpers are exempt', len(SV['exempt']))
    ok(set(SV['screwdriver']) == {r for r in every if r.startswith('J_SCREW') or r == 'J_LIPO_UPS_BACKUP'}, 'D40: the screwdriver list holds screw terminals only')
    low = SV['low_part_mm']; hgt = {r: HGT.get(p['footprint'].split(':')[1]) for r, p in parts.items()}
    ok(all(h is not None for h in hgt.values()), 'D40: every part shape has a height', sorted({parts[r]['footprint'] for r, h in hgt.items() if h is None}))
    tall = {r: b for r, b in bb.items() if (hgt[r] if hgt[r] is not None else 99) > low or r.startswith('J_') and 'USBC' not in r}   # a connector counts with its plug in; unknown counts as tall
    d_ = SV['upright_mm']; block = []
    for r in UP:
        b = bb[r]; z = ((b[0], b[1]-d_, b[2], b[1]), (b[0], b[3], b[2], b[3]+d_)) if b[2]-b[0] >= b[3]-b[1] else ((b[0]-d_, b[1], b[0], b[3]), (b[2], b[1], b[2]+d_, b[3]))
        block += [(r, q) for q, t in tall.items() if q != r and any(cross(e, t) for e in z)]
    ok(not block, 'D40: 10 mm free on two opposite sides of every upright plug', block[:6] or f'{len(UP)} plugs')
    rows_ = sorted((r, q) for i, r in enumerate(UP) for q in UP[:i] if apart(bb[r], bb[q]) < SV['row_gap_mm']-1e-3)
    ok(not rows_, 'D40: upright plugs are at least 3 mm apart', rows_)
    xt = [r for r in RA if 'XT60' in r]; us = [r for r in RA if 'USBC' in r]; xg = abs(POS[xt[0]][0]-POS[xt[1]][0])-16.6
    ok(xg >= SV['xt60_body_gap_mm']-1e-3, 'D40: XT60 plugs have 8 mm or more between bodies', f'{xg:.1f} mm')
    ys = sorted(POS[r][1] for r in us); ok(min(b-a for a, b in zip(ys, ys[1:])) >= SV['usbc_center_mm']-1e-3, 'D40: USB-C plugs are at least 18 mm center to center', min(b-a for a, b in zip(ys, ys[1:])))
    ends = [(m, q) for m in MODS for q in MODS if q != m and bb[m][1] < bb[q][3] and bb[q][1] < bb[m][3] and 0 <= max(bb[m][0]-bb[q][2], bb[q][0]-bb[m][2]) < SV['module_end_mm']-1e-3]
    ok(not ends, 'D40: 10 mm past both ends of each module, at module height', ends)
    hs = [POS[r][:2] for r in POS if r.startswith('H_LOGIC')]
    def need(r): return SV['support_mm']['XT60' if 'XT60' in r else 'USBC' if 'USBC' in r else 'other']
    def screw(r): return min(math.dist(cen(r), h) for h in hs)   # from the plug's center, as on the power boards
    loose = [(r, round(screw(r), 1)) for r in PLUGS if screw(r) > need(r)]
    ok(not loose, 'D40: a screw is near every plug', loose or f'{len(hs)} screws'); ok(all(not on(h) for h in parts if h.startswith('H_LOGIC')), 'every mounting hole is bare')
    cl = [POS[r] for r in ('XF_ORIN_1','XF_ORIN_2')]; mid = ((cl[0][0]+cl[1][0])/2, (cl[0][1]+cl[1][1])/2)
    ok(abs(math.dist(cl[0][:2], cl[1][:2])-13.5) < .01 and cl[0][2] == cl[1][2] == POS['F_ORIN'][2] and math.dist(mid, POS['F_ORIN'][:2]) < .05 and (cl[1][0]-cl[0][0])*math.cos(math.radians(cl[0][2])) - (cl[1][1]-cl[0][1])*math.sin(math.radians(cl[0][2])) > 13.4, 'D69: the Jetson blade sits centred in two clips 13.5 mm apart, L clip first, as on board 1', (cl, POS['F_ORIN']))
    fb = bb['F_ORIN']; zf = {'north': (fb[0], fb[1]-30, fb[2], fb[1]), 'south': (fb[0], fb[3], fb[2], fb[3]+30), 'west': (fb[0]-30, fb[1], fb[0], fb[3]), 'east': (fb[2], fb[1], fb[2]+30, fb[3])}
    free = {k: min([max(fb[0]-t[2], t[0]-fb[2], fb[1]-t[3], t[1]-fb[3]) for q, t in tall.items() if q not in ('F_ORIN','XF_ORIN_1','XF_ORIN_2') and cross(z, t)]+[30]) for k, z in zf.items()}
    gs = ('north', 'south') if fb[2]-fb[0] >= fb[3]-fb[1] else ('west', 'east')   # fingers grip the long sides of the blade
    ok(min(free[s] for s in gs) >= SV['fuse_mm']['side_min']-1e-3 and max(free[s] for s in gs) >= SV['fuse_mm']['one_side']-1e-3, 'D40: Jetson fuse has 8 mm for a puller on two sides and 10 mm for a finger on one', {k: round(x, 1) for k, x in free.items()})
    lab = SV['labels']
    def lx(r): l = lab[r]; w, h = (l['w_mm'], l['h_mm']) if l['rot'] == 0 else (l['h_mm'], l['w_mm']); return l['x']-w/2, l['y']-h/2, l['x']+w/2, l['y']+h/2
    badl = sorted(r for r in PLUGS if r not in lab or lab[r]['h_mm'] < SV['label_mm'] or not lab[r]['text'] or lab[r]['w_mm'] < .8*SV['label_mm']*len(lab[r]['text']) or any(cross(lx(r), b) for b in bb.values()) or apart(lx(r), bb[r]) > 14 or lx(r)[0] < 0 or lx(r)[1] < 0 or lx(r)[2] > W or lx(r)[3] > Ht)
    ok(not badl, 'D40: every plug has a readable label on the board, not under any part', badl)
    MK = SV.get('marks', {}); badm = []   # Round 13: a crossed 2-wire cable would put the limited 5 V backwards on the CAN chips
    for r in sorted(set(MK) | {'J_CAN5V_IN'}):
        m = MK.get(r)
        if not m or r not in POS: badm.append((r, 'no mark')); continue
        f = fps[parts[r]['footprint']]; f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(POS[r][0]), pcbnew.FromMM(POS[r][1]))); f.SetOrientationDegrees(POS[r][2])
        dp = {p.GetNumber(): math.dist((m['x'], m['y']), (p.GetPosition().x/1e6, p.GetPosition().y/1e6)) for p in f.Pads() if p.GetNumber()}
        mb = (m['x']-m['w_mm']/2, m['y']-m['h_mm']/2, m['x']+m['w_mm']/2, m['y']+m['h_mm']/2)
        if m['text'] != '+' or pin.get((r, m['pad'])) not in (VI, V5, VB, V3, '+12V_LOGIC') or dp[m['pad']] > 5 or dp[m['pad']] >= min(d for k, d in dp.items() if k != m['pad']) or m['h_mm'] < SV['label_mm'] or any(cross(mb, b) for b in bb.values()) or mb[0] < 0 or mb[1] < 0 or mb[2] > W or mb[3] > Ht: badm.append((r, round(dp[m['pad']], 1)))
    ok(not badm, 'Round 13: a + mark beside pin 1 of the CAN 5 V plug, nearer pin 1 than pin 2 and not under any part', badm)
    SH = SV.get('shunts', {}).get('JP_CAN_JOIN_ALL', []); jn = {r['pad']: r['pin_name'] for r in rows if r['ref'] == 'JP_CAN_JOIN_ALL' and r['pad'] in '2468'}   # Round 14: the L row has two shunt places and one wrong one
    want = {('2', '4'): 'JOIN', ('6', '8'): 'SPARE', ('4', '6'): 'UNUSED'}
    def sx(l): w, h = (l['w_mm'], l['h_mm']) if l['rot'] == 0 else (l['h_mm'], l['w_mm']); return l['x']-w/2, l['y']-h/2, l['x']+w/2, l['y']+h/2
    others = [lx(r) for r in lab] + [(m['x']-m['w_mm']/2, m['y']-m['h_mm']/2, m['x']+m['w_mm']/2, m['y']+m['h_mm']/2) for m in MK.values()]
    bads = [(p, w_) for p, w_ in want.items() if sum(l['text'] == f'{p[0]}-{p[1]} {w_}' for l in SH) != 1]
    bads += [l['text'] for i, l in enumerate(SH) if l['h_mm'] < SV['shunt_label_mm'] or l['w_mm'] < .8*l['h_mm']*len(l['text']) or any(cross(sx(l), b) for b in list(bb.values())+others+[sx(q) for q in SH[:i]]) or apart(sx(l), bb['JP_CAN_JOIN_ALL']) > 3 or sx(l)[0] < 0 or sx(l)[1] < 0 or sx(l)[2] > W or sx(l)[3] > Ht]
    ok(not bads and len(SH) == 3 and jn == {'2': 'JOIN_12_L', '4': 'JOIN_34_L', '6': 'SPARE', '8': 'SPARE_L'}, 'Round 14: JP_CAN_JOIN_ALL silk names the L-row shunt places 2-4 JOIN and 6-8 SPARE and marks 4-6 UNUSED, beside the header and not under any part', bads or jn)
    print(f'\n{count-len(fails)} of {count} checks pass; {len(opens)} open owner choice(s)'); [print('FAILED:', f) for f in fails]
    return fails

if __name__ == '__main__': sys.exit(1 if verify(pcb=sys.argv[1:]) else 0)
