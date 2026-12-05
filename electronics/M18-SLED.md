# M18 four-contact sled

This design is untested. Sizes are in mm. Letters A to H are sources in [M18-RAIL.md](M18-RAIL.md). **Trim** means adjust it at the fit test. **Ours** means our choice, with no source.

## The four contacts

Use B+, B−, J1 and J2. Leave out C.

Milwaukee's [chainsaw parts sheet][F] shows four battery lines: B+, B−, DC and DP. We think DC and DP are J1 and J2, because D's 4-pin footprint uses J1 and J2 and skips C. We do not know which is which.

| Pin | Direction | Volts above that pack's B− |
|---|---|---|
| B+ | out of pack | 12.5 to 21 (D) |
| B− | return | 0 |
| J1 | out of pack | 3.3 to 5 (D); 0.81 asleep, 3.3 awake (E) |
| J2 | into pack | 0 to 12 (D); 8.8 awake (E); about 20 (D's code notes) |

The sources disagree on J2. Measure before driving it.

**C:** that chainsaw works without it, so leaving C open should be safe when discharging. Never charge through the sled. C may be live, so cover it.

**Data:** D's code reads five cell voltages and temperature. Adding the cells gives pack voltage. No source shows this working while discharging. [Hackaday][had] says some readings need a charger or an earlier read. So measure voltage and current ourselves.

**Two packs in series:** the upper pack's B− joins the lower pack's B+. The upper data pins therefore sit about 18 to 21 V higher (12.5 V when empty). Use a separate isolated data link for each pack. D uses light-based isolators.

## Current: 60 A target

No published continuous rating was found for any M18 tool block. The clues are weak:

- D's code lists time counters up to 200 to 210 A. Its author notes "could be watts".
- A shop [claims][pta] 40 A continuous for an adapter (search).
- A post says a 9 Ah pack overheated at 60 A (search).

| Limit | At 60 A (our math, except wire ratings) |
|---|---|
| Blade, if 6.35 × 0.81 copper | 0.36 W in 25 mm: fine. Brass is about 4 times hotter |
| Contact of 0.2, 0.5 or 1.0 mΩ | 0.7, 1.8 or 3.6 W. The pack's spring sets its grip |
| 10 AWG | rated 60 A open, 51 A enclosed ([Ancor][anc]) |
| 8 AWG | rated 80 A open, 68 A enclosed (Ancor) |
| Joint | solder the full tail; ordinary crimps do not fit a blade |

**Answer:** copper blades and 8 AWG can carry 60 A on paper. Spring grip and pack heat are unknown, so no current is proven yet.

Use 8 AWG for B+ and B−, and 24 AWG for J1 and J2. Blade area must match the real tool block or be larger. Fuse each pack.

**Test:** try 20, 40, then 60 A. Hold each until the temperature stops rising. Stop at a 30 °C rise (ours). The highest step that passes is our limit.

## Contact block

Use a ready-made block.

1. **Generic 4-pin block**, [32 × 27 × 26][amz] (search): first choice. D's board fits a common 4-pin block, with legs 5.63 and 11.25 each side of center.
2. **Milwaukee 22-56-1376**, [$3.17][term]. B's parts list names it. Size is about 33 × 24.6 (search). Blade count: not found.

Blade size, metal, tail type, rating and stock: not found. Measure a block first. Clamp its flange under a bolted cover. B's side grooves are undercuts.

## Parts

| Feature | Start | Trim to | Source |
|---|---|---|---|
| Base | 70 × 83 × 8 | none | B: 68 × 82.9; rest ours |
| Rail length | 45.75 | none | B |
| Slot width | 47.0 | 46.5 | A, then B |
| Gap between lips | 41.66 | 38.0 | A, then B and C |
| Lip thickness | 3.68 | 6.0 | A, then B |
| Slot height | 7.5 | 6.85 | B, then A |
| Latch wall to end wall | 58.25 | at fit test | B |
| Tooth gap | 46.5 | 47.0 | B, then A |
| Latch pocket width | 57.0 | 54.38 | B, then A |
| Latch pocket length | 12.5 | at fit test | B |
| Key-rib space | 6.0 to 11.1 from center, 3.0 deep | at fit test | B, C |
| Block opening width | 27.0 | at fit test | B |
| Block height above slot | 13.5 | at fit test | B |

- **Rails:** two bolted L-shaped pieces. A straight cutter reaches every face. Each has three M4 × 12 socket-head screws from the base side into inserts (ours).
- **Latch catch:** a small plate with a straight face, on two M3 socket-head screws in slots, ±2 adjustment (ours). Leave 20 of finger space at each button (ours).
- **Polarity key:** rib space on the B+ side only, a red mark, and a keyed connector.
- **Wires:** out through the end wall, held by a bar on two M3 socket-head screws. J1 and J2 get their own hole, 10 away from power wires (ours).
- **Printing:** base flat. Rails stand on end, so the layers do not split at the lip.

## Height

B's layout adds 13.5 above the slot. If Milwaukee's 89 includes the rail, the sled adds 13.5. If not, it adds 27.0, because the slot is 13.5 deep. Only 13.5 beats the current 24.

## Insert and remove

Turn the load off. Slide the pack in, contact end first, until both buttons click. Tug to check. To remove, press both buttons and slide back.

## Needs a real pack

- Rail, latch, rib and contact sizes
- Spring grip and heat
- Whether the pack shuts off at 60 A
- J2 voltage, and data while discharging

[F]: https://documents.milwaukeetool.com/54-40-2770.pdf
[had]: https://hackaday.com/2025/09/14/reverse-engineering-the-milwaukee-m18-diagnostics-protocol
[pta]: https://powertoolsadapters.com/products/milwaukee-18v-to-milwaukee-12v-battery-adapter
[anc]: https://docs.navico.com/view/362211770/64/
[amz]: https://www.amazon.com/ECSiNG-Connector-Electrical-Compatible-48-11-1815/dp/B0FM61LMCD
[term]: https://www.repairtoolparts.com/milwaukee-parts/miscellaneous-parts/milwaukee-22-56-1376-replaces-22-56-0025-terminal-block-assy
