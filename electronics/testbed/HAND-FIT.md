# Test board: parts the owner fits by hand

JLC charges a loading fee for every Extended part type in an order (about $3 a type). These through-hole parts have few joints, so the owner solders them, as on the core (D110). Each has `populate` 0 in `parts.csv`, so `tools/fab.py` leaves them out of the JLC BOM and CPL. Buy them in the same LCSC cart as the boards.

| Ref | Part | LCSC | Qty | Joints | Fitting |
|---|---|---|---|---|---|
| `J_PORT_A`, `J_PORT_B` | XT30PW(2+2)-M.G.B, right angle | C19268030 | 2 | 8 (2 power, 2 signal each) | Mate a stock RS02/RS06 lead while soldering so the plug sits square at the east edge. Before the first motor, check with a meter which signal hole reaches the lead's CAN_H wire: the footprint gives pad 4 as CAN_H, which is not yet checked on a real part (breakout6 open item). |
| `C_ACT_BULK` | PA100V220M12X17, 220 µF 100 V polymer, 12.5 x 17 mm | C54915544 | 1 | 2 | Pad 1 (square, silk +) is +. Fit it last. |
| `U_XIAO` | Two 1x7 2.54 mm headers: the male strips that come with the XIAO, or two 8.5 mm female strips to keep the module removable (as the logic board's sockets) | off-board (Amazon) | 2 | 14 | The square pad is pin 1 (D0); the USB end faces the board's south edge. |

Total per board: 5 parts, 3 kinds, 24 joints. JLC solders no through-hole part on this board, so its hand-soldering charge does not apply. The XT30 power pins join a 1 oz pour and the ground plane solidly; a 60 W iron with a chisel tip is enough on a two-layer board.

Other through-hole items the owner adds, with no LCSC part: wires or ring lugs on the M3 terminals, a GH1.25 pigtail on `J_CAN`, NTC beads on `J_NTC1` and `J_NTC2`, and the XIAO module on its headers.
