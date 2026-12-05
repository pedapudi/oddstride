# M18 sizes for drawing the sled

Web research, 2026-12-03. Nobody measured a pack for this. All sizes are mm.

- **Draw now:** rail slot, latch catch, contact spacing and key space agree across unrelated parts.
- **Make adjustable:** latch catch, lips and blades.
- **Unproven:** contact grip and safe current.

**How to read this.** Most sources are tool sides: a slot only limits the pack. *High*: two unrelated measured sources within 0.3. *Medium*: one measured source. *Low*: photo, text or our reasoning. **Head**: the pack's wide rail. **Roof**: the sled face above it. **Head stop**: the wall its front hits. **Nose**: the contact block part inside the head's notch. **Hump**: the raised pack end with the lights.

## Sources

| Code | What | Trust |
|---|---|---|
| A, B, C, D | Four old sources | See [M18-RAIL.md](M18-RAIL.md) |
| N | [Soldering-station mesh][N], drawn from caliper measurements; photographed with an XC5.0 | New, best |
| R | [Clip, meshes and dimensioned drawing][R], photographed on a CP3.0. Same author as C, so they count as one | New |
| S | [Breathing-hood receiver mesh][S] | New | New |
| M | Milwaukee side photos of [FORGE 8.0][M8] and [12.0][M12], scaled by printed length; about 2% error | New |
| T | [Pack teardown][T]: photos and pin list | New |

Files: `scripts/`, `downloads/`.

## 1. Rail

| Size | Draw | Range | Sources | Confidence |
|---|---|---|---|---|
| Slot width (head is narrower) | 47.0 | 46.5–48.5 | A, N, S 47.0; B 46.5; R 48.5 | high |
| Lip gap (neck is narrower) | 38.5 | 38.0–38.5 | B, R 38.0; S 38.1; N 38.5 | high |
| Roof to lip | 7.2 | 6.85–7.5 | A 6.85; B, N 7.5; M head 6.35–6.6 | medium |
| Lip thickness | 5.5 | 3.7–6.2 | A, N, B, C | medium |
| Roof to lip bottom | 12.7 | up to 13.0 | N 13.0; R 13.2 | high |
| Head length before hump | 64.5 | 64–65.5 | M, both packs; R fits at 65.2 | low |
| Side taper | none | – | A, B, N, S | high |

The hump leans, so end the sled at most 64 past the stop at the roof and 59 at the lip bottom. Leave the front corners open: N and R show rounded head corners.

## 2. Latch

| Size | Draw | Range | Sources | Confidence |
|---|---|---|---|---|
| Latch wall to head stop | 57.3 | 57.0–58.3 | N 57.34; R, S 57.0; B 58.25; M 56.1–56.4 | high |
| Latch wall to block nose | 45.3 | 44.5–45.4 | N 45.25; R 45.4; S 44.5 | high |
| Pocket span | 57.0 | 56.1–57.0 | B, N, R, S | high |
| Catch gap | 47.0 | 46.5–48.5 | A, N, S 47.0; B; R | high |
| Pocket length | 13 | 10.6–15.9 | N, B, R, S; M tooth 10.5 | medium |
| Tooth top below head top | 4.1 | 4.0–4.2 | M | low |
| Tooth span, released | – | 48.5–54.4 | R, A limits | low |
| Tooth span, pressed | – | under 46.5 | B limit | low |
| Travel, each side | – | 1–4 | our math | low |

The tooth's flat face points toward the hump. A's pocket is smaller (8.2 × 54.38); unexplained. Button size: not found.

## 3. Contacts

| Size | Draw | Range | Sources | Confidence |
|---|---|---|---|---|
| Order, contact end away, from above | B−, J2, C, J1, B+ | – | D; T lists −, input, charge, output, + | medium |
| B+ to B− | 22.5 | 22.0–22.9 | N, D 22.5; R 22.8; C 22.0 | high |
| J1, J2 from center | 5.6 | 5.56–5.63 | R, D | high |
| Blade thickness | 0.8 | 0.8–1.0 | N, R slots; 0.81 tab | medium |
| Blade width (upright) | 6.35 | 6.3–6.35 | N; R's tab | medium |
| Blade past nose | 9.9 | – | R drawing | medium |
| Blade top below roof | 3.2 | 0.2–4.7 | R 0.2; N 4.7 | low |
| Nose width | 26.5 | 26.0–27.0 | N 26.5; R 26.6; S 26.0 | high |
| Nose past head stop | 12.0 | 11.7–12.6 | R, N, S | medium |

No new check: flange grooves 33 × 3 (B), block and legs (D). Pack slot width and depth: not found.

## 4. Key rib

| Size | Draw | Range | Sources | Confidence |
|---|---|---|---|---|
| Space from center, B+ side | 6.0–11.1 | rib inside 6.6–10.65 | B, R, N, C | high |
| Space top below roof | 10.5 | 10.5–11.75 | B, R, N | medium |
| Space past head stop | 11.5 | 9.75–11.5 | N 11.1; M 10.8–11.1; B 9.75 | medium |
| Rib height | – | about 1.5–2 | M, R | low |

R and T photos together show the rib on the B+ side.

## 5. Packs

| Size | FORGE 8.0 | FORGE 12.0 | Confidence |
|---|---|---|---|
| Length × width × height | 134.6 × 86.4 × 88.9 | 147.3 × 86.4 × 104.1 | medium (maker) |
| Bottom to head top | 79.5 ±1 | 94.5 ±1 | low |
| Hump above head top | 10.5 | 9.8 | low |
| Head front to pack front | 16.2 | 17.0 | low |
| Weight, kg | 1.08 | 1.50 | medium (maker) |

**The maker's height includes rail and hump**: the photos scale to 90.8 and 104.7 with both. Balance point: not found.

## 6. Current

| Evidence | Number | Confidence |
|---|---|---|
| Any adapter or tool block, temperature measured at known current | none found | – |
| T: clone pack, about 10 A | pack interior 20 °C above room | low for contacts |
| 9 Ah pack at constant 60 A ([search only][G]) | reached 70 °C shutdown; page refused us | low |
| [Adapter seller][W] | 40 A, 80 A for 2 s, claim only | low |

Keep the older 30 A plan until a heat test.

## What we still cannot trust

| Size | Draw | Allow |
|---|---|---|
| Latch catch position | 57.3 | slide 56.5–58.5 |
| Catch gap | 47.0 | trim to 46.5 or 48.5 |
| Roof to lip | 7.2 | shim to 6.9, file to 7.5 |
| Lip gap | 38.5 | file to 39.5 |
| Blade top below roof | 3.2 | move ±1.5 |
| Nose past head stop | 12.0 | shim 11.5–12.5 |
| Key space past stop | 11.5 | open to 13 |
| Pack pocket | maker size | 2 all round |
| Grip and current | none | heat test |

N and R are shown with XC5.0 and CP3.0 packs; S names no pack. No source fitted a FORGE pack.

[N]: https://hackaday.io/project/190764-soldering-station-for-milwaukee-m18-batteries
[R]: https://github.com/retrobuiltRyan/M18-Battery-Clip
[S]: https://github.com/jhobart/OpenSourcePAPR
[M8]: https://www.milwaukeetool.com/products/48-11-1881
[M12]: https://www.milwaukeetool.com/products/48-11-1813
[T]: https://www.kirich.blog/en/reviews/batteries/982-milwaukee-m18-power-tool-battery.html
[G]: https://toolguyd.com/milwaukee-m18-battery-guide/
[W]: https://powertoolsadapters.com/products/aeg-18v-to-milwaukee-18v-battery-adapter
