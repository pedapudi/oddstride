# Test board: parts the owner fits by hand

JLC charges a loading fee for every Extended part type in an order (about $3 a type). These through-hole parts have few joints, so the owner solders them, as on the core (D110). Each has `populate` 0 in `parts.csv`, so `tools/fab.py` leaves them out of the JLC BOM and CPL. Buy them in the same LCSC cart as the boards.

| Ref | Part | LCSC | Qty | Joints | Fitting |
|---|---|---|---|---|---|
| `J_PORT_A`, `J_PORT_B` | XT30PW(2+2)-M.G.B, right angle | C19268030 | 2 | 8 (2 power, 2 signal each) | Mate a stock RS02/RS06 lead while soldering so the plug sits square at the east edge. Before the first motor, check with a meter which signal hole reaches the lead's CAN_H wire: the footprint gives pad 4 as CAN_H, which is not yet checked on a real part (breakout6 open item). |
| `C_ACT_BULK` | PA100V220M12X17, 220 µF 100 V polymer, 12.5 x 17 mm | C54915544 | 1 | 2 | Pad 1 (square, silk +) is +. Fit it last. |
| `U_XIAO` | Two 1x7 2.54 mm headers: the male strips that come with the XIAO, or two 8.5 mm female strips to keep the module removable (as the logic board's sockets) | off-board (Amazon) | 2 | 14 | The square pad is pin 1 (D0); the USB end faces the board's south edge. |

Total per board: 5 parts, 3 kinds, 24 joints. JLC solders no through-hole part on this board, so its hand-soldering charge does not apply. The XT30 power pins join a 1 oz pour and the ground plane solidly; a 60 W iron with a chisel tip is enough on a two-layer board.

Other through-hole items the owner adds, with no LCSC part:
- wires or ring lugs on the M3 terminals;
- a GH1.25 pigtail on `J_CAN`;
- an NTC bead on `J_NTC1`;
- the XIAO module on its headers, running `firmware/testbed_idf/` (ESP-IDF 6.1; `idf.py set-target esp32c6 build`, or `esp32c5` for a C5, then `idf.py flash` over the XIAO's USB; `PROCEDURES.md`, section "Firmware"). It can be flashed on or off the board;
- a twisted pair on `J_MID` (pad 1 MID, pad 2 GND, square pad 1) to the middle-wire bench supply (`PROCEDURES.md` section S);
- the link test cable (section L): a JST GH 5-pin cable of the robot's link length, or two GH 5-pin pigtails joined to that length, with its five wires soldered pin for pin to `J_LINK_N` and `J_LINK_F` (pad 1 square on both). The board pads follow the link's own pinout, 1 AUX_EN (open on both rows), 2 GND, 3 SDA, 4 SCL, 5 +5V_LINK (open at the near end), so a pigtail's wire n goes to pad n at both ends. Leave both rows empty for every other test: the far-end bus then hangs off the shifters alone and the main I2C bus is unaffected.
