# Placement notes

1. Parts on both sides (Standard assembly). Small parts may go below. Keep 0402 or larger.
2. Current path, in order and wide: battery connector, fuse, clamp, diode FETs, shunt, hot-swap FETs, motor rail. Use pours, not tracks.
3. Put the clamp within 10 mm of the fuse. Put each motor fuse beside its connector.
4. Shunt sense lines (pads 2 and 3) run as a pair, with nothing else on them.
5. Place the TPS48111 beside the shunt and FETs. Place LM5050 beside its FETs.
6. Put TMP1075 on the hot-swap FET copper. Keep the LM393 chips away from it.
7. Raise the four precharge resistors 3 mm off the board.
8. Isolation: keep 8 mm between PWR_GND and LOGIC_GND copper on every layer. Only U_PDN_I2C_ISO, the U_ISO_12V supply and C_PE_YCAP cross the gap. (8 mm is a design choice, not a certified distance.)
9. Keep the supply's input and output pin groups on their own sides of the gap.
10. Brake loop: FET, diode, fuse and terminal close together.
11. MPQ4242B: input and output capacitors within 3 mm; keep both switch nodes short.
13. Main path carries 60 A: use pours on every layer.
12. Connector edges: motor ports S, logic connectors E, battery W.

14. U_ISO_12V (14.9 mm) needs a metal plate on its four M3 holes, or about 300 LFM of air. Parts over 10 mm stay outside the logic board footprint.

15. Right-angle plugs: the mating face must sit on the board edge, facing out. The mated plug reaches about 10 mm past the edge, plus the wire bend.
16. Keep the two fan electronic fuses (U_FAN_EFUSE_1 and 2) near their headers, and U_USBC_EFUSE near the USB-C block, so a fault on one does not heat the others.
17. C_ISO12_OUT_B, C, D go close to the supply's output pins 4 and 8.
18. Keep TP_PD*_SDA, TP_PD*_SCL and the JP_PD*_OFF jumpers where a probe and a knife can reach them: the chips are programmed on the board.
