# M18 packs: data contacts, self-cutoff and discharge data

**Result.**
- An M18 pack has no switch in its discharge path.
- It decides the cutoff from its weakest cell group and tells the tool on J2, as a plain level: about 3 V for go, 0 V for stop. The tool does the switching.
- Per-group cell voltages are readable only through an active serial link, the one a charger uses.
- No independent discharge of a FORGE pack down to 2.5 V per cell has been published.

**What this means for the robot.**
- The two proposed bench tests can be dropped (see "Bench tests").
- J2 is the per-group 2.5 V signal the core cannot otherwise see. Acting on it would change D44 ("no board reads the data pins for now").

## Sources and their standing

| Tag | Source | Standing |
|---|---|---|
| [TS-005] | Tool Scientist, YouTube, 2023-10-26, https://www.youtube.com/watch?v=q7spzrIbdKY | Scope measurements on older packs |
| [TS-003] | Tool Scientist, 2023-07-12, https://www.youtube.com/watch?v=UXM25F7FG38 | Measured: resistor-load discharge, signal faked |
| [TS-F12] | Tool Scientist, FORGE 12.0 teardown, 2024-11-09, https://www.youtube.com/watch?v=T_HrJB2KraE | Teardown |
| [TS-011] | Tool Scientist, 2025-02-01 (video 011) | Teardown: cells, front-end chip |
| [MJ] | mnh-jansson/m18-protocol, `m18.py`, 2024–2025, https://github.com/mnh-jansson/m18-protocol; issues #18 (2025-09-20) and #34 (2025-09-28) | Hobby reverse engineering, widely used |
| [FR] | fred314159265/m18-usb-interface, https://github.com/fred314159265/m18-usb-interface | Hobby hardware: an isolated reader |
| [HAD] | Hackaday, Maya Posch, 2025-09-14 | Secondary report |
| [QR] | quagmirerepair.com, 2023 | Hobby measurement (2000 baud on an older pack) |

Sources the research could not read:
- Battery Mooch's JP40 data: the forum copy sits behind a browser check, Endless Sphere refuses automated access, and the originals are on Patreon.
- A BudgetLightForum 40 A cell test (2024-08-08) gave 4084 mAh, but its own thread disputes the readings, so it is not used.

## 1. What the data contacts carry

**On a tool there is no data, only stop and go** [TS-005]:
- The tool sends a pulse of at least 12.7 V, lasting 20–40 ms, on J1 to wake the pack.
- The pack then holds J2 near 3 V for go, and pulls it to 0 V for stop when it is low or hot. There are no in-between levels.
- J2 can source only about 20 µA, so a reader needs a very high input impedance.
- With no load the pack goes back to sleep after about 2 min 40 s. A load of 0.7–2 A keeps it awake.
- Near empty, J2 bounces, dropping and recovering several times, so a reader must latch or debounce it.

**On a charger it is a serial link, which the reader must start** [MJ]:
- Settings: 4800 baud, 8 data bits, 2 stop bits, with each byte's bit order reversed.
- The reader resets the pack with a break, then sends commands. J2 is the pack's input (0–12 V) and J1 its 3.3 V output.
- Readable values:
  - the five cell-group voltages in mV (register 0x400A);
  - temperature;
  - total amp-seconds and watt-seconds;
  - counts of low-voltage events, of discharges to empty, and of charges started below 2.5 V;
  - current histograms.
- FORGE packs answer, and have extra registers that have not been decoded.
- Some reads work only on a charger [HAD].
- No source shows the link working while the pack drives a load.
- `BATTERIES.md`'s old terminal row described charger mode only. It now records both modes.

**Confidence:** medium on the tool-mode details, which rest on one hobby source that agrees with [MJ]'s voltage checks; high on the serial protocol.

## 2. Self-cutoff

- **No discharge switch.** [TS-F12] found one MOSFET in the FORGE 12.0 (a CSD18511, on the charge pin) and a 15 A fuse. [MJ] issue #18 says the same. In [TS-003], an older pack drained to zero on a resistor load with the signal faked.
- **Trip level.** On a High Output 12 Ah pack, the tool stopped when the weakest group reached 2.5 V, with the pack still at 16 V. The same 2.5 V held for the other 21700 packs tested (8, 6 and 3 Ah). Older 18650 packs went down to 2.0 V. The trip is on plain voltage, not corrected for current [TS-005].
- **FORGE packs.**
  - They use a Renesas RAA489250 front end, do not balance their cells, and use Ampace JP40 cells [TS-011].
  - The FORGE trip level itself has not been measured.
- **Confidence:** high that there is no discharge switch; medium-high that a FORGE pack stops its tool through J2 at 2.5 V on its weakest group.

## 3. Published discharge data

- No independent FORGE 8.0 or 12.0 discharge to 2.5 V was found. Pack Wh can't be compared with the estimate in `reviews/cutoff-runtime/REPORT.md`.
- One pack-level point supports that report's finding that little charge lies below the cutoff. An older 5 Ah pack ran 16.5 min to its J2 stop; forced down to 2.0 V per cell, it added only 27 s, about 3 % [TS-003].

## Bench tests

- **Probing J1/J2: dropped.** Both modes are documented, so no scope is needed. Two cheap checks remain optional:
  - with a multimeter, confirm that a FORGE pack holds J2 near 3 V while a load runs;
  - read the per-group voltages at rest with [MJ]'s script, a 3.3 V USB-serial adapter and a transistor that drives J2 to 12 V, or with [FR]'s isolated board. Imbalance shows best near half charge.
- **Discharging a pair to 2.5 V per cell: dropped from the bench.**
  - Whether the pack cuts itself off is answered: it doesn't.
  - The core's INA237 can integrate Wh from full charge to the cutoff in normal running, to compare with the runtime study's 277–284 Wh.

## What a reader would need

**For stop and go (cheap):**
- A very high-impedance input on each pack's J2 (a MOSFET gate or comparator), with its threshold near 1.5 V.
- A J1 wake pulse of at least 12.7 V for 20–40 ms, repeated whenever J2 drops while the robot is idle.
- Debouncing or latching, because of the bounce near empty.

The upper pack's J2 and J1 are referenced to the middle wire, about 21 V above ground, so its stage must be level-shifted or isolated.

**For per-group voltages (harder):**
- An active serial master that drives J2 to 8–12 V. That conflicts with J2's go signal.
- Holding J2 above 7.1 V counts as a charge in the pack's log.
- It is unproven whether the pack answers under load, so use it only at rest.
