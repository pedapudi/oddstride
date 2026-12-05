# Galvanic Isolation Review: Motor Power vs. Logic

## 1. Internal isolation solves few hazards at 30–58.8 V

Each robot holds 12 RobStride actuators (RS02–RS06) and off-robot-charged batteries (30–42 V nominal; 58.8 V max 14S, `DECISIONS.md` D1a) in one chassis (`ACTUATORS.md §1`). Today, `MPQ0125V3NBC`, two `CA-IS3020S`, four `ISO7721`, `C_Y_ISO1`, and `J_CAN5V` (`D52`) isolate motor power (`pdn/`, 60 A) from computer power (`pdn2/`) and logic (`logic/`).

| Hazard | Real | Magnitude | Non-isolated handling |
|---|---|---|---|
| Shock | No | ≤58.8 V DC (<60 V ES1, [IEC 62368-1](https://webstore.iec.ch/publication/27412)) | Handled; 2.5–2.6 mm gaps already disclaim safety insulation (`logic/placement_notes.md:60`). |
| CAN offset | Small | ≤0.6 V motor + ≤0.15 V logic (`J_LINK` + 7.5 mΩ XT60, 12.8 A; `pdn2/CHANGES.md:105`) | Handled. `CAN_ISO_GND` ties to `PWR_GND` via `J_CAN5V`, so motor drop crosses CAN today; <0.8 V fits [TCAN1042H](https://www.ti.com/lit/ds/symlink/tcan1042h.pdf) ±30 V `V_CM` and [ISO 11898-2](https://www.ti.com/lit/an/slla270/slla270.pdf) −2 to +7 V. |
| Motor `I` & `di/dt` | If looped | 60 A steady, 100 A burst, 242 A trip (`pdn/DECISIONS.md` P27, P9) | Handled via star ground at `pdn/`, `ACT1210L` chokes, ±30 V `V_CM`. |
| Lost ground | Severe | ≤11.6 A (`pdn2/` in); 30–58.8 V float | Needs redundant grounds, high-side `EN`, ≥60 V CAN ESD (Section 2). |
| Bench loops | On bench | ≤11.6 A or motor fault into 5 A USB-C | Fails bare; isolate upstream USB-C via [ISOUSB211](https://www.ti.com/lit/ds/symlink/isousb211.pdf) (480 Mbit/s, 5 kVrms), closing F05 loops (`pdn2/CHANGES.md:105–111`). |
| Regen & chopper | Yes | Brake ≤59.9 V (P3); short overshoot ~80 V (`pdn/sim.py:107`; [5.0SMDJ60CA](https://www.littelfuse.com/products/tvs-diodes/surface-mount/5-0smdj/5-0smdj60ca) `V_C` 96.8 V) | Needs 80–100 V buck ([LM5146](https://www.ti.com/lit/ds/symlink/lm5146.pdf); 65 V [LM5143-Q1](https://www.ti.com/lit/ds/symlink/lm5143-q1.pdf) fails) + 12 V OVP crowbar to blow `F_AUX` before 30–58.8 V kills [TPS259827O](https://www.ti.com/lit/ds/symlink/tps25982.pdf) (30 V max) and Jetson. |
| ESD | Yes | 8–15 kV port strikes | Handled; solid planes shunt ESD better than 1 nF `C_Y_ISO1`. |
| USB 480 Mbit/s & IMU/ADC | Minor | 90 Ω USB; LDO IMUs; `INA228`/`INA237` on `PWR_GND` | Improved; dropping the 8 mm `logic/` split restores `In1.Cu` USB return (3 of 4 pairs fail today, `layout/logic/NOTES.md:184`). |

## 2. Lost-ground faults split into two distinct failure modes

Non-isolated ground paths are `J_LINK` (five 16 AWG grounds plus `LINK_LOOP` arm interlock), `pdn2/`-to-`logic/` 12 V XT60 alongside 1 A GH4 telemetry ground (parallel today), four 2-wire CAN chains (`ACTUATORS.md §7`), and upstream USB-C. Remove low-side `Q_BRICK` (`pdn2/parts.csv:112`); opening it floats `pdn2/` to battery voltage.

- **Open `pdn2/` negative (`J_LINK` GND open, `VBAT_AUX` live):** Unplugging `J_LINK` cuts `VBAT_AUX` and `LINK_LOOP` together; losing all five grounds requires harness shear. Without isolation, `pdn2/` and `logic/` float to 30–58.8 V. Up to 11.6 A returns via `J_LINK` I2C diodes (killing I2C ICs across all boards), `D_CAN_TVS_1..4` into CAN pairs and motor PHYs, and any earthed laptop USB. Today, `U_ISO_12V` shuts off cleanly.
- **Open actuator negative (XT30 return open, `+` and CAN intact):** The motor floats to 30–58.8 V, driving `CANH`/`CANL` high via internal diodes. Because `CAN_ISO_GND` ties to `PWR_GND` today and sibling motors share `PWR_GND`, this hits sibling PHYs and avalanches `D_CAN_TVS_k` ([PESD2CANFD24V-T](https://assets.nexperia.com/documents/data-sheet/PESD2CANFD24V-T.pdf), `V_BR` 25.5 V min, `I_PPM` 2.6 A) in both designs. Swapping `PESD2CANFD24V-T` for ≥60 V ESD diodes (or `TCAN1042HGV` ±70 V fault / ±8 kV ESD) is mandatory either way. Without `ISO7721`, only >70 V break spikes or a shorted `TCAN1042HGV` reach the STM32 and 5 V rail.

## 3. Published legged robots share chassis ground and isolate host USB

- **mjbots Quad A1 (`moteus` + `pi3hat` r4.5):** 48 V XT30 power and five 5 Mbit/s CAN-FD buses share one non-isolated ground; r4.5 adds ±58 V fault protection and bans low-side ground switching ([pi3hat](https://github.com/mjbots/pi3hat), [moteus](https://github.com/mjbots/moteus)).
- **ODRI Solo 12:** 24 V quadruped using one non-isolated ground across power, master, and `micro_driver` boards ([power-board](https://github.com/open-dynamic-robot-initiative/power-board)).
- **RobStride, Unitree, ODrive:** RS02–RS06 and GO-M8010-6 omit bus isolation, sharing power negative in XT30(2+2); isolation sits at host USB adapters (`ACTUATORS.md §7`, [RobStride](https://github.com/RobStride/Product_Information), [ODrive](https://docs.odriverobotics.com/)).

## 4. Board cost, heat, area, routing, and cables

| Metric | Keep full isolation | Drop internal iso + `ISOUSB211` |
|---|---|---|
| Parts / types | 661 pop., 97 Extended | −35 iso parts (15 `logic/`, 10+brick `pdn2/`, 9 `pdn/`); +~48 for 2-phase buck, crowbar, 2× `BSS138` I2C (D17-safe), `ISOUSB211` → **+~13 parts, +1–2 Extended** |
| BOM delta | `MPQ0125V3NBC` $105 + 4× `ISO7721` $11 + 2× `CA-IS3020S` $2 + `TPS2553`/GH4 $4 = **~$122** | 2-phase `LM5146` buck + crowbar $25–30 + [ISOUSB211](https://www.ti.com/lit/ds/symlink/isousb211.pdf) $12 = **~$37–42** (**saves ~$80–85/robot**; no hand-fit brick, D47) |
| Heat (12.6 / 24.8 A) | 93.5% ([MPQ0125V3NBC](https://www.murata.com/en-us/products/productdetail?partno=MPQ0125V3NBC), `pdn2/CHANGES.md:277`): **10.5 / 20.7 W** (cold plate or 400 LFM) | 95.5–96% buck ([LM5146](https://www.ti.com/lit/ds/symlink/lm5146.pdf)): **6.3–7.1 / 12.4–14.0 W** (~33% less heat across 4 FETs + 2 inductors) |
| Area & routing | `logic/` loses 842 mm² gap + 4× SOIC-16W (~1,300 mm², 345 opens, `layout/logic/NOTES.md:177`); `pdn2/` 252 mm² gap + 2,149 mm² brick (0 DRC); P02 margin 0.01 V (`pdn2/CHANGES.md:85`) | Frees **~1,150 mm²** on `logic/` to close routing; deletes P02 hack; re-lays out `pdn2/` (~2,000 mm² buck) |
| Cables | Keeps GH4 `J_CAN5V` (D52) | **Removes `J_CAN5V`** |

## 5. Recommendation and reversal conditions

Drop internal isolation, star-ground once at `pdn/`, and isolate `J_USBC_UPSTREAM_DATA` via self-powered `ISOUSB211` (host VBUS powers side 1; no isolated DC-DC, [ISOUSB211](https://www.ti.com/lit/ds/symlink/isousb211.pdf)). Four guardrails apply: replace `Q_BRICK` with high-side `EN`; add a 12 V OVP crowbar ahead of `U_LOGIC_EFUSE`; swap `PESD2CANFD24V-T` for ≥60 V ESD diodes; translate 3.3↔5 V I2C across `J_LINK` with two power-off-safe `BSS138` FETs.

Keep full isolation under four conditions:
- Battery voltage exceeds 60 V DC.
- Schedule blocks re-laying out DRC-clean `pdn2/` for a 300 W 100 V buck and crowbar.
- Bench tests show >70 V CAN break spikes.
- `pdn2/` USB-C PD ports must charge earthed loads on a grounded bench PSU.

**Recommendation: Drop internal motor-to-logic isolation using a single star ground at `pdn/`, fit a 100 V non-isolated 12 V buck with OVP crowbar and ≥60 V CAN ESD diodes, and isolate only upstream USB-C via `ISOUSB211`.**
