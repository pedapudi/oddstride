# Battery pack assumption

Owner decision, 2026-12-04: Tinfox carries two M18 FORGE 8.0 Ah packs. The 12.0 Ah pack is too large for this robot.

- Size the battery bay to the FORGE 8.0 everywhere.
- Take the pack's body dimensions, rail and latch geometry, release-button position and mass from a published or reliable measured source. Cite the source and mark each figure as published, third-party measured or unknown.
- The provisional 94 x 134 x 89 mm envelope and any sizing for the 12.0 Ah pack are withdrawn.
- The pack as modelled before this decision is 86.4 mm in the direction that faces the hip motors, with 3.8 mm clearance to the motor. Whether the 8.0 needs the bay to grow is to be derived from the cited dimensions; it may not.

## Pack figures (pack-mounting study, `scratch/hang/`, 2026-12-04)

| Figure | Value | Source |
|---|---|---|
| Body envelope | 134.6 x 86.4 x 88.9 mm | published (manufacturer specification sheet) |
| Mass | 1.08 kg per pack | published; a transport test summary lists 1.04 kg |
| Rail direction | lengthwise | published photos only |
| Release | paired buttons on the upper sides, beside the latch | published photos only |
| Rail, latch and button dimensions | unknown | no reliable measured source found |

The 86.4 mm width equals the pack already modelled in the bay, so the existing bay (3.8 mm pack-to-motor clearance) is sized for this pack. The body study confirms whether anything needs to grow.

Sources: manufacturer product page for part 48-11-1880 and its specification image; a distributor-hosted lithium battery test summary. URLs are in `scratch/delegate/hang/report3.md`.
