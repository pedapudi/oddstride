# LOGIC board layout notes

Board 110 x 112 mm (unchanged), six layers, JLC06161H-7628 stackup as set by gen.py
(F/B 0.07 mm finished copper, In1-In4 1 oz). 400 parts, 265 nets, all parts on the top side;
through-hole parts are fitted by JLC (D64). KiCad project: `electronics/tools/out/logic/`.

| File in this folder | Purpose |
|---|---|
| `place_logic.py` | Writes `tools/out/logic/positions.csv` from the frozen positions: fixed-part overrides, then a raster re-placement of the passives next to their pins, keeping copper corridors and hole rings free |
| `layout.json` | Copy of `tools/out/logic/layout.json`: the four 480 Mbit/s pairs, 0.25 mm gap, 1.25 mm skew tolerance |
| `route_logic.py` | All copper: planes, hand-drawn switch nodes and regulator grounds, USB pairs, local power copper, short local nets, supply vias, signals, fill, DRC |
| `diag.py` | Classifies open signal connections by cause on a power-only board (see "Open connections by cause") |
| `finish.py` | Scripted fixes after routing: zone priorities, bank 2 bridge vias, same-net zone merge |
| `repair.py` | The finisher: one larger search per connection that DRC still reports open, existing copper kept |
| `post-spec.json` | post.py spec: isolation gap and the four 480 Mbit/s pairs |
| `rules.py` | Measures the prose rules of `logic/placement_notes.md` on the routed board; output in `rules.txt` |
| `verify_out.sh` | Runs the frozen `logic/verify.py` against the output positions and board |
| `diffz.py` | 2-D field solver for the USB pair geometry |
| `render.py` | PNG views of the board |

Order of work: `gen.py`; `place_logic.py`; `place.py --no-auto ../logic`; `route_logic.py`; `finish.py`; `repair.py`; checks.


## Status

Not finished: **79 connections are open** in KiCad DRC (1014 pad-to-pad connections, 92.2 % routed).
Board: `route_logic.py` run 7 (new layer plan, scripted pairs) + `finish.py` + one `repair.py` finisher pass
(closed 1). DRC errors besides the open connections: 6 clearance errors inside the U_ORIN_MON footprint.
Parity: 0. All four 480 Mbit/s pairs are coupled.

## Placement

All 400 parts on the top side. Source positions: `logic/positions.csv`; placed copy: `tools/out/logic/positions.csv`
(stale reference `J_UMBILICAL_ORIN_XT60` reconciled there). `place_logic.py` keeps the notes-fixed parts at their
source places except the moves under owner items, and re-places 191 passives next to their pins, outside the
copper corridors of the 480 Mbit/s pairs and outside a 4.8 mm circle around each screw (3.0 mm at H5).

| Rule (logic/placement_notes.md) | Measured (`rules.txt`) | Result |
|---|---|---|
| Only U_CAN_ISO_1..4, U_CAN_ISO_SUP_5, C_Y_ISO1 cross the gap | J_CAN5V_IN courtyard 0.32 mm2 inside | FAIL (owner item) |
| No copper on any layer in the gap | 0.0000 mm2 | PASS |
| USB-C mouths on the W edge | courtyards at x = 0.46 mm | PASS |
| XT60s on the N edge | courtyards at y = 0.10 mm | PASS |
| Oscillator 25 mm from regulators | bucks 42.1 mm, inductors 33.4 / 33.7 mm, U_LDO_3V3_CLEAN 22.8 mm | FAIL (LDO, owner item) |
| Regulators 10 mm from USB pairs and hub crystals | bank 1 buck 1.8 mm, L_BUCK5_B1 5.9 mm, LDO 2.6 mm from pair copper; bank 2 > 17 mm | FAIL (owner item) |
| Hub crystals touch their hubs | 0.06 mm | PASS |
| 5 V regulators 15 mm apart | 21.0 mm | PASS |
| Hot loop: 100 nF within 1.5 mm of input and ground pads | 0.70 / 0.70 mm, both banks | PASS |
| Switch nodes on F.Cu only, smallest area | 0 vias; 75.9 and 63.1 mm2 including pads | PASS |
| Regulator thermal vias into both ground planes | 24 and 26 within 4 mm | PASS |
| Kelvin sense R_ORIN_SNS 3/4 to U_ORIN_MON | separate tracks 3.3 / 5.3 mm, 1.68 mm apart | PASS |
| Seven M3 holes, copper 3 mm from the hole edge | H1 2.48, H2 2.71, H3 2.87, H4 3.00, H5 2.13, H6 3.00, H7 2.86 mm | FAIL at H1, H2, H3, H5, H7 (see owner items) |
| No via in spring-contact pads | 0 | PASS |
| U_LDO_3V3_CLEAN 400 mm2 tab copper | 26 mm2 on F.Cu + In2 as rules.py counts; the 400 mm2 B.Cu +3V3_CLEAN area under the tab is not counted | FAIL as measured |
| Antenna ends 10 mm clear | breakout sockets, parts and plane copper at all five modules | FAIL (owner item) |
| verify.py (frozen) | 683 of 683 pass, 4 open owner choices | PASS |
| D40 Jetson fuse hand space | north 11.2, south 30, west 30, east 0.9 mm | PASS |

## Layer plan (arbiter decisions 1a and 1c)

| Layer | Copper |
|---|---|
| F.Cu | signals; switch nodes (top only, no vias); local supply pours; fuse-blade tips; regulator ground hubs |
| In1.Cu | LOGIC_GND over the logic side, CAN_ISO_GND over the isolated side, split at the gap |
| In2.Cu | signals |
| In3.Cu | +12V_LOGIC: 27 mm wide at the inlet (y < 28, 14 A), 11 mm (x 16-27) to the regulators (8.5 A); +5V_USBC_BANK2 strip x 0-16, y 28-104 (16 mm); signals east of x = 27.6 |
| In4.Cu | LOGIC_GND / CAN_ISO_GND, split as In1 |
| B.Cu | west strip x < 18.5 (y 28-84) and x < 13 (y 84-101) is a signal layer over the In4 ground; +5V_SYS over the rest of the logic side; +5V_USBC_BANK2 outlet area x 13-43, y 84-101; +12V_LOGIC at the inlet; +12V_ORIN_IN under its clip; +3V3_CLEAN 20 x 20 mm under the LDO; +5V_CAN_ISO_BUS over the isolated side |

Widths from IPC-2221 (k = 0.024 internal, 1 oz = 35 um, 20 K rise): 14 A needs 19.5 mm, 8.5 A needs 9.8 mm,
9 A needs 10.6 mm. The In3 12 V band (11 mm for 8.5 A south of the inlet: bank 2 4.9 A + bank 1 2.3 A at 12 V from
their 10.56 / 4.94 A output limits at 90 %, plus the 12 V terminal 0.76 A) and the bank 2 strip (16 mm for 9 A)
meet this. Bank 2 bridge from its B.Cu outlet to the In3 strip: 9 A x 1.25 / 0.5 A per 0.3 mm via = 23 vias
needed; **12 fit** in the 2.4 mm overlap (x 13-16), enough for 4.8 A (owner item). Supply and ground pins of all
ICs (127 pins) get their plane vias before any signal is routed; 3 remain without a via.

## Routing

- **480 Mbit/s pairs, 90 ohm** on F.Cu over In1 ground (0.18 mm prepreg, er 4.4, 0.07 mm copper, 15 um mask):
  W 0.25 mm, gap 0.25 mm -> 90.6 ohm by `diffz.py` (single 50.6 ohm; post.py's own solver: 87.2 ohm).
  Nearby: W 0.25 / gap 0.22 -> 89.1; W 0.20 / gap 0.20 -> 94.9; on the JLC nominal 0.21 mm 7628 prepreg,
  W 0.25 / gap 0.22 -> 93.7 ohm.

| Pair | Method | Skew | Not side by side | Notes |
|---|---|---|---|---|
| HUB1_UP | router (coupled) | 0.00 mm | 2.2 mm (breakout) | |
| HUB_CASCADE2 | scripted | 0.02 mm | 5.5 mm, of which 2.6 mm crossover | D-/D+ swap: DM dips to In2 through two vias at (35.2, 40.8) and (36.1, 42.2), ground vias beside each; path runs east of LED_STRIP_LOGIC_8 and west under the module diode, past the hub 2 crystal |
| USB_EXP1 | scripted | 0.02 mm | 2.0 mm | room made by moving C_LED_STRIP_8/2 and other passives out of the corridor |
| USB_EXP2 | router (coupled) | 0.02 mm | 2.2 mm | |

  pair_check: HUB1_UP ok; HUB_CASCADE2, USB_EXP1, USB_EXP2 FAIL on small missing-ground areas under the pairs
  (1.18, 0.26, 0.028 mm2: via antipads in In1 beside the lanes). post.py: unreferenced length 1.5-2.3 mm per line.
- **12 Mbit/s and CAN pairs** are not side by side (the router routes their nets alone). Split lengths
  (copper farther than 0.6 mm from its partner): XIAO2_USB 104.8 of 104.8 mm, XIAO4_USB 71.1/71.1, HUB2_SUP 36.2/38.4,
  XIAO_SUP_USB 5.2/5.2, USBC_15W_1_DP/DN_CONN 14.7/16.6, USBC_15W_2 5.5/5.5, USB_UP_DP/DN_CONN 15.1/15.6,
  CAN_STAR_12 102/102, CAN_STAR_34 60.3/60.3, XIAO_INTERNAL_CANFD2 193.3/196; XIAO1_USB and XIAO3_USB are open.
- Supply copper narrower than its class width (necks at fine-pitch pins) is drawn as copper areas.
- **Vias:** 780 through vias, 0.6 / 0.3 mm. **Tracks:** F.Cu 2529 mm, In2 1607 mm, In3 1583 mm, B.Cu 121 mm.

### Open connections (79 in 56 nets, `tools/out/logic/routing-drc.json`)

| Net | Open | Between |
|---|---|---|
| `+12V_LOGIC` | 3 | XF_ORIN_1.1 to R_LED_LOGIC_12V.1; zone '+12V_LOGIC F.Cu' to C_BUCK5_B1_IN3.1; zone '+12V_LOGIC F.Cu' to C_BUCK5_B2_IN2.1 |
| `+3V3_CLEAN` | 3 | U_SYNC_STAR_BUF.5 to Track; C_SYNC_BUF.1 to U_SYNC_STAR_BUF.5; J_SBC_GPIO_5V.6 to zone '+3V3_CLEAN F.Cu' |
| `+5V_AUX` | 1 | F_AUX_5V.2 to J_SUP_RGB_GPIO.1 |
| `+5V_CAN_ISO_BUS` | 1 | C_CAN_PHY_VIO_3.1 to Track |
| `+5V_SYS` | 2 | C_BUCK5_B1_FF.1 to zone '+5V_SYS F.Cu'; C_LDO3V3_IN.1 to zone '+5V_SYS F.Cu' |
| `+5V_USBC_BANK2` | 6 | U_EFUSE_PORT_2.5 to C_PORT2_IN.1; U_EFUSE_PORT_2.5 to zone '+5V_USBC_BANK2 F.Cu'; C_USBC1_IN.1 to C_PORT2_IN.1; zone '+5V_USBC_BANK2 F.Cu' to U_USBC_PORT_1.7; U_USBC_PORT_2.7 to zone '+5V_USBC_BANK2 F.Cu'; zone '+5V_USBC_BANK2 F.Cu' to U_USBC_UP_CC.5 |
| `BUCK5_B1_FB` | 2 | R_BUCK5_B1_FB_TOP.2 to Track; U_BUCK_5V_BANK1.13 to R_BUCK5_B1_FB_BOT.1 |
| `BUCK5_B1_MODE` | 1 | U_BUCK_5V_BANK1.18 to Track |
| `BUCK5_B1_VREG5` | 1 | Track to U_BUCK_5V_BANK1.17 |
| `BUCK5_B2_FB` | 1 | Track to U_BUCK_5V_BANK2.13 |
| `BUCK5_B2_SS` | 1 | C_BUCK5_B2_SS.1 to U_BUCK_5V_BANK2.14 |
| `BUCK5_B2_VREG5` | 1 | Track to U_BUCK_5V_BANK2.17 |
| `CAN1_MCU_TXD` | 1 | U_CAN_ISO_1.5 to R_CAN_TXD_PU_1.2 |
| `CAN2_MCU_TXD` | 1 | U_CAN_ISO_2.5 to Track |
| `CAN3_MCU_TXD` | 1 | U_CAN_ISO_3.5 to R_CAN_TXD_PU_3.2 |
| `CAN4_ISO_TXD` | 1 | U_CAN_ISO_4.12 to U_CAN_PHY_4.1 |
| `CAN4_MCU_RXD` | 1 | POGO_XIAO4_D11_RX.1 to U_CAN_ISO_4.4 |
| `CAN_STAR_12_L` | 2 | R_CAN_JOINTERM_12.2 to Track; JP_CAN_JOIN_ALL.2 to R_CAN_JOINTERM_12.2 |
| `LED_LOGIC_12V_A` | 1 | R_LED_LOGIC_12V.2 to LED_BI_PWR_12V_5V.1 |
| `LOGIC_5V_PGOOD` | 3 | TP_5V_PGOOD.1 to U_BUCK_5V_BANK2.16; U_BUCK_5V_BANK1.16 to U_BUCK_5V_BANK2.16; POGO_SUP_MTCK.1 to U_BUCK_5V_BANK1.16 |
| `LOGIC_GND` | 6 | zone 'LOGIC_GND F.Cu' to C_PORT2_IN.2; C_SCREW_DVDT.2 to zone 'LOGIC_GND F.Cu'; U_EFUSE_PORT_1.2 to R_PORT1_ILM.2; U_EFUSE_PORT_1.8 to U_EFUSE_PORT_1.2; U_EFUSE_ORIN.8 to U_EFUSE_ORIN.2; Track to LED_BI_PWR_12V_5V.4 |
| `LOGIC_WS2812_CHAIN_2_3` | 1 | LED_STRIP_LOGIC_3.3 to LED_STRIP_LOGIC_2.1 |
| `LOGIC_WS2812_CHAIN_7_8` | 1 | LED_STRIP_LOGIC_8.3 to LED_STRIP_LOGIC_7.1 |
| `ORIN_DVDT` | 1 | Track to C_ORIN_DVDT.1 |
| `ORIN_EN` | 1 | U_EFUSE_ORIN.1 to Track |
| `ORIN_ILM` | 1 | Track to U_EFUSE_ORIN.9 |
| `PORT1_EN` | 1 | U_EFUSE_PORT_1.1 to Q_PORT1_EN.3 |
| `PORT2_DVDT` | 1 | C_PORT2_DVDT.1 to U_EFUSE_PORT_2.7 |
| `PORT2_EN` | 2 | U_EFUSE_PORT_2.1 to Track; R_PORT2_EN_B.1 to R_PORT2_EN_T.2 |
| `SBCHDR_ILM` | 1 | R_SBCHDR_ILM.1 to U_EFUSE_SBC_HDR.9 |
| `SBCUSB_ILM` | 1 | R_SBCUSB_ILM.1 to U_EFUSE_SBC_USB.9 |
| `SCREW_EN` | 1 | R_SCREW_EN_B.1 to U_EFUSE_SCREW.1 |
| `SCREW_ILM` | 1 | U_EFUSE_SCREW.9 to R_SCREW_ILM.1 |
| `SUP_CANFD2_RXD` | 1 | U_SUP_CANFD_CTRL_2.2 to U_CAN_ISO_SUP_5.4 |
| `SUP_D0_WS2812_RGB` | 1 | U_RGB_BUF.2 to Track |
| `SUP_D10_SPI_MOSI` | 1 | U_SUP_CANFD_CTRL_2.11 to U_XIAO_SUP_5.11 |
| `SUP_MCP2_INT0_GPIO0` | 1 | Track to U_SUP_CANFD_CTRL_2.9 |
| `USBC1_REF_RTN` | 1 | Track to U_USBC_PORT_1.9 |
| `USBC2_REF` | 1 | Track to U_USBC_PORT_2.10 |
| `USBC_15W_1_DP_CONN` | 1 | J_USBC_DATA_15W_1.A6 to Track |
| `USBC_15W_2_DP_CONN` | 2 | J_USBC_DATA_15W_2.A6 to J_USBC_DATA_15W_2.B6; J_USBC_DATA_15W_2.B6 to U_USBC_15W_ESD_2.3 |
| `USBC_PORT1_ATTACH_N` | 2 | U_USBC_PORT_1.19 to R_PORT1_ATTACH_PU.2; R_PORT1_ATTACH_PU.2 to Q_PORT1_EN.1 |
| `USB_UP_CC1` | 1 | U_USBC_UP_CC.11 to Track |
| `USB_UP_CC2` | 2 | J_USBC_UPSTREAM_DATA.B5 to U_USBC_UP_CC.13; U_USBC_UP_CC.13 to Track |
| `USB_UP_DP_CONN` | 1 | J_USBC_UPSTREAM_DATA.B6 to J_USBC_UPSTREAM_DATA.A6 |
| `XIAO1_I2C1_SCL` | 1 | J_QWIIC_I2C_1.4 to Track |
| `XIAO1_I2C1_SDA` | 1 | Track to J_QWIIC_I2C_1.3 |
| `XIAO1_USB_DM` | 1 | U_USB_HUB_1.7 to POGO_XIAO1_USB_DM.1 |
| `XIAO1_USB_DP` | 1 | U_USB_HUB_1.8 to POGO_XIAO1_USB_DP.1 |
| `XIAO2_I2C1_SCL` | 1 | J_QWIIC_I2C_2.4 to R_QWIIC_SCL_2.2 |
| `XIAO2_I2C1_SDA` | 1 | J_QWIIC_I2C_2.3 to Track |
| `XIAO3_I2C1_SDA` | 1 | Track to J_QWIIC_I2C_3.3 |
| `XIAO3_USB_DM` | 1 | U_USB_HUB_1.3 to POGO_XIAO3_USB_DM.1 |
| `XIAO3_USB_DP` | 1 | U_USB_HUB_1.4 to POGO_XIAO3_USB_DP.1 |
| `XIAO4_I2C1_SCL` | 1 | J_QWIIC_I2C_4.4 to Track |
| `XIAO4_I2C1_SDA` | 1 | Track to J_QWIIC_I2C_4.3 |

### Causes

- Escape order at the eFuses, regulators and CC controllers: the IC supply vias (placed first so that no supply pin
  is fenced, decision 1b) now take the escape room of the neighbouring signal pins: 17 of 69 short local nets
  (FB, SS, VREG5, MODE, ILM, dVdt, EN, CC references) failed right after them. Closing these needs a per-IC fan-out
  pattern that gives each pin, supply or signal, its own escape direction and via site.
- The six "placement" opens of the previous pass are not placement blocks: on the final board every one of those
  pads escapes 3 mm on the signal layers, with pads and keep-outs only and with the final copper (U_CAN_ISO_4.4 only
  with pads alone). They are congestion between hub 1 / the QWIIC row / the XIAO pogo rows and the far ends.
- Cross-board nets (QWIIC I2C to the modules, hub 1 to the XIAO pogo pads, LED chain) failed after the west strip
  filled; the custom router has no rip-up, so later nets cannot displace earlier ones.

## Checks (final copper, run once)

| Check | Result |
|---|---|
| KiCad DRC with parity | 6 errors (clearance inside U_ORIN_MON), 36 warnings (12 dangling escape stubs, 7 slivers, 17 silk), 79 unconnected, 0 parity |
| verify.py | 683 of 683 pass, 4 open owner choices |
| pair_check.py | 1 ok, 3 FAIL (missing ground under the pairs, see above) |
| post.py isolation | no copper in the gap; minimum 2.4 mm In1-In1 at (90.8, 102.1), where the notes' gap narrows to the 2.4 mm C_Y_ISO1 strip (y > 102); 8 mm elsewhere by the zone outlines |
| post.py pairs | skew 0.00-0.02 mm, Zdiff 87.2 ohm, unreferenced 0-2.3 mm per line |
| power_check.py | 19 of 40 load cases pass; the 12 V inlet and bank 2 width cases pass |

Failing power cases and what each needs:

| Case | Cause | Needs |
|---|---|---|
| (inside the cases below and below their pass/fail line) | U_EFUSE_PORT_2 pin 5, LDO pin 3, F_AUX_5V pins 1/2, QWIIC and SBC header 3.3 V pins, U_EFUSE_SCREW pin 5 not joined | those open connections closed |
| ground, 18-25 A (8 cases) | 4-7 ground vias at 0.60-0.87 A against 0.5 A / 1.25 | a second via beside each listed via |
| CAN 5 V / CAN ground at 0.9 A limit (5 cases) | single vias at 0.9 A | 3 vias per transition (0.9 x 1.25 / 0.5 = 2.25) |
| camera port 2 VBUS, 3 and 4.56 A | In2 track at 259-671 C; 2 vias at 4.56 A | F pour >= 0.8 mm (2 oz outer) or In2 >= 4.1 mm; 12 vias per transition |
| camera port 1 VBUS, 4.56 A | F copper 43 C | F copper >= 0.8 mm along the path |
| +5V_AUX, 3 A | In2 copper 164 C, 1 via | In2 >= 2.3 mm or F >= 0.45 mm; 8 vias |
| switch nodes at 15.87 A limit | neck copper 78-80 C | about 4.5 mm neck width at the current limit (transient case; trades against the small-area rule) |
| 3.3 V into the terminal, 1.1 A | In3 copper 38 C | In3 >= 0.6 mm |

## Tool edits (logged in `electronics/layout/TOOLS-LOG.md`)

- `tools/place.py`: `evaluate()` checks the body outline of a part with no pads and no courtyard (F_ORIN blade).
- `tools/router.cpp`: obstacle kind 4 = keepout for tracks only (vias pass).
- Used, not edited: gen.py `bom_from_footprint` (layout.json), which cleared the 16 parity issues.

## Owner items

Moves of notes-fixed items (source -> output positions):

| Item | From (x, y, rot) | To | Why |
|---|---|---|---|
| H_LOGIC_HS_M3_3 | 27.5, 44.0 | 27.5, 44.6 | its ring blocked hub 1 pins 1/2 (cascade pair) |
| H_LOGIC_HS_M3_5 | 102.0, 7.5 | 102.8, 6.8 | room for C_CAN_PHY_VIO_1 and D_CAN_TVS_1; U_XIAO_2 within 40 mm of a screw (40.2 -> 39.6 mm) |
| H_LOGIC_HS_M3_7 | 19.5, 61.5 | 22.2, 62.8 | its ring closed the port-1 pair path; 0.3 mm further south than before to clear TP_5V_SYS |
| U_CAN_PHY_SUP_5 | 98.5, 52.0, 90 | 98.8, 52.45, 90 | courtyard was 0.19 mm inside the gap |
| U_CAN_ISO_3 | 92.0, 61.25 | 92.0, 61.6 | room for U_CAN_PHY_SUP_5 |
| C_CAN_PHY_VCC_SUP | 102.1, 51.6, 90 | 102.25, 51.6, 90 | between the moved PHY and the TVS |
| L_CAN_CMC_1 | 102.0, 2.3 | 102.1, 1.7 | clear of H5 |
| C_CAN_PHY_VIO_1 | 106.6, 10.3 | 100.0, 10.8 | beside its PHY after the H5 move |
| R_ORIN_SNS | 30.5, 17.0, 0 | 30.5, 17.0, 180 | the two 7 A paths do not cross |

Hole copper rings below 3 mm that remain (nearest copper is a pad): H1 2.48 mm (J_QWIIC_I2C_1 mounting pad,
notes-fixed), H2 2.71 (C_CAN5V_BULK, source position), H3 2.87 (Y_USB_HUB1 pad 2; the crystal touches the hub by
the notes), H5 2.13 (R_CAN_TERM_1, R_CAN_TERMB_1, C_CAN_PHY_VIO_1: the iso corner has no other room), H7 2.86
(U_USB_HUB_2 pin 8 / TP_5V_SYS). Track and pour keep-outs are the full 4.6 mm radius except where a netted pad is
nearer.

Decisions and faults:
1. Bank 2 bridge: 12 vias carry 4.8 A at the margin; 9 A needs 23. Needs a wider overlap of the B.Cu outlet area
   and the In3 strip (the B outlet area cannot grow west without hole-clearance errors against the existing west
   signals) or a second F.Cu feed from the inductor to the In3 strip.
2. U_ORIN_MON footprint (`logic/lib.pretty`): pad gaps 0.15 mm < 0.16 mm rule: the 6 DRC clearance errors.
3. J_CAN5V_IN courtyard 0.32 mm2 in the gap (frozen label blocks the move; about 0.2 mm south would clear it).
4. Antenna keep-out infeasible at all five modules (frozen positions).
5. Y_SUP_CANFD_40M 22.8 mm from U_LDO_3V3_CLEAN (rule 25 mm).
6. USB pair copper 1.8 mm from U_BUCK_5V_BANK1, 5.9 mm from L_BUCK5_B1, 2.6 mm from U_LDO_3V3_CLEAN (rule 10 mm).
7. F_AUX_5V 75 mm from J_SCREW_LOGIC_5V; U_EFUSE_PORT_2 25 mm from its connector (source positions).
8. check.py's current screening (0.236 A per via) is unattainable for supply drops; power_check.py is the test used.

## Weak spots

- 79 open connections, including U_EFUSE_PORT_2 pin 5 (bank 2 input), three eFuse ground pins and several
  regulator control pins: not buildable as is.
- 12 Mbit/s and CAN pairs not side by side (lengths above).
- Bank 2 bridge via count below the calculated 23.
- Supply necks at fine-pitch pins as narrow as 0.2 mm, checked only by power_check.py.

STATUS: logic routed 92.2 % (79 open); DRC 6 footprint errors, parity 0; four USB pairs coupled; not finished.
