# M18 rail and contact geometry

Web research, 2026-12-02. No pack was measured. All numbers are mm.

**File**: measured from a file. **Text**: read on the page. **Search**: seen only in a search summary. **NF**: not found.

## What we know

- Three models show the rail. We wanted six; we found only three.
- The three models may all fit one pack. Each author chose a different clearance, so a slot is only a limit on the pack.
- A Milwaukee chainsaw drawing shows four battery contacts: B+, B−, DC and DP. The drawing does not say which of DC and DP is J1 and which is J2.
- Milwaukee says all M18 packs fit M18 tools, [text][forge]. We found no FORGE drawing.

## Sources

| Code | What it is | Licence |
|---|---|---|
| A | [Wall holder mesh][A], 2023 | MIT |
| B | [Adapter mesh][B], 2021 | GPL-3.0 |
| C | [Clip mesh and board][C], 2024 to 2025 | BSD-3-Clause |
| D | [Board footprint, photos][D] and [pack-reading code][I] | Unlicense |
| E | [m18-protocol][E], page text only | none stated |
| F | [2727-20 chainsaw parts sheet][F] | public sheet, viewed only |
| G | Milwaukee 22-56-1376 tool block, [search][hanes] | public listing |
| H | Generic 4-pin block, [search][amz] | public listing |
| P, Q | Patents [US11728538][P] and [US11251508][Q] | public text |

A, B, C, D, G and H give sizes. A and B are not tools; they are holders or adapters. The authors look unrelated; we cannot prove it.

## Rail, from A, B and C (file)

The pack rail has a wide **head** on a narrower **neck**. A **lip** is the part of our adapter that reaches under the head.

| Dimension | A | B | C |
|---|---|---|---|
| Gap between lips | 41.66 | 38.0 | 38.0 between arms |
| Lip thickness | 3.68 | 6.0 | 6.2 arm |
| Slot width | 47.0 | 46.5 | NF |
| Slot height | 6.85 | 7.5 | NF |
| Lip length | 17.05 | 45.75 | 25.0 arm |
| Side taper | none | none | none on arms |
| End stop | none | flat wall | NF |
| Key rib space from center | NF | 6.0 to 11.0 | 6.0 to 11.1 |
| Key rib space, depth | NF | 3.0 | 2.3 |

C's arms go under the rail by our reading; C does not say so. P gives tool rail steps of about 0.5, text.

## Why they disagree, and the pack size this allows

A gap only has to be wider than the neck, and a lip only has to be thinner than the space under the rail. So 41.66 and 38.0 can both work. These limits hold only if every model fits a real pack; none is tested.

| Pack feature | Largest that fits all | Smallest that makes sense |
|---|---|---|
| Rail head width | 46.5 (B) | above 41.66, so A's lips can hold it |
| Rail head height | 6.85 (A) | NF |
| Neck width | 38.0 (B, C) | NF |
| Space under the rail | NF | 6.2 if C's arms go there, else 6.0 (B) |
| Latch span, released | 54.38 (A) | above 47.0, so A's teeth hold it |

## Latch

There is one button on each side, at the end away from the contacts (D photo). A uses 8.0 to 8.3 from lip end to latch wall; B uses 12.5. Those also depend on lip length, so they do not show where the latch sits. B has 58.25 from latch wall to end wall. Travel: NF.

Pocket width: 54.38 (A), 57.0 (B). Pocket depth past tooth: 3.69 (A), 5.25 (B). Tooth gap: 47.0 (A), 46.5 (B).

**Direction:** contact end first (B file, D photo). The key rib is on the B+ side (D photo).

## Contacts

| Item | Finding |
|---|---|
| Order, contact end away, from above | B−, J2, C, J1, B+ (D photo) |
| B+ to B− | C: 22.0. D: 22.5 (file) |
| J1 and J2 from center | D: 5.63 (file) |
| Block outline | D: 33 × 28 (file). G: 1.3 × 0.97 in, about 33 × 24.6 (search). H: 32 × 27 × 26, four pins (search) |
| Block opening and flange grooves | B: 27.0 wide; 33.0 × 3.0 grooves (file) |
| Blade width and length | NF |
| Blade thickness | Q: 0.8 to 1.2, for a pack up to 80 V, so it may not be M18 (text) |

D's pads fit a block's solder legs, so they may not match blade centers.

## Safe to draw

For a first test piece: lip gap 41.66, slot width 47.0, lip thickness 3.68, slot height 7.5. Open ends. Leave space for the key rib: 6 to 11.1 from center, 3 deep, on the B+ side. Check contact order with a meter.

## Must be measured on a pack

- Head, neck, rail length, and space under the rail.
- Latch place, height, shape and travel.
- Contact slots, spacing, blade width, thickness and depth.
- Key rib, stop and shoulder.
- Whether Milwaukee's 89 height includes the rail.

## First fit-test piece

Print two 17-long bolted L rails with the loose sizes. Keep metal away from the contacts; they may be live. Slide the pack through by hand. Then try gauge strips of 3.68, 6.0 and 6.2, gaps of 38.0, 41.66, 46.5 and 47.0, and a plastic comb of 22.0 and 22.5. Record which fit. Slide-in sled design: [M18-SLED.md](M18-SLED.md).

## Sources that refused us

Printables, Thingiverse, MakerWorld, device.report, uspto.report, GrabCAD, Hanes, Codeberg and several shops refused or limited us. We used no workaround.

[A]: https://github.com/g-harel/project-plans/tree/098b68eddbfb973b04cb44a4a614c9d5f131bb0d/plans/m18-mount
[B]: https://github.com/makerblueprint/retrospecification/tree/792ea0bbd86617ad93cf32d4d12688e21fdb8b2f/modules/adapters/power/adapter-battery-milwaukee-m18
[C]: https://github.com/retrobuiltRyan/M18-Battery-PCB-Clip/tree/639119a04b04208098891d32815009983cdaaac2
[D]: https://github.com/fred314159265/m18-usb-interface/tree/f11dbcbe6dde146e2cac66c05ae35ed3fd04e143
[E]: https://github.com/mnh-jansson/m18-protocol
[F]: https://documents.milwaukeetool.com/54-40-2770.pdf
[I]: https://github.com/fred314159265/m18-protocol-rs
[P]: https://patents.google.com/patent/US11728538B2/en
[Q]: https://patents.google.com/patent/US11251508B2/en
[forge]: https://www.milwaukeetool.com/products/48-11-1881
[hanes]: https://www.hanessupply.com/milwaukee-22-56-1376
[amz]: https://www.amazon.com/ECSiNG-Connector-Electrical-Compatible-48-11-1815/dp/B0FM61LMCD
